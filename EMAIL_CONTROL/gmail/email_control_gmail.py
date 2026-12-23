#!/usr/bin/env python3
"""Deterministic Gmail control over CDP (agent Chrome profile, port 9240).

    python email_control_gmail.py senders [--query Q] [--all-tabs]
    python email_control_gmail.py list    --from SENDER [--query Q]
    python email_control_gmail.py mark-read --from SENDER [--confirm]

Read-only unless --confirm is passed to mark-read. No credentials are read, stored or printed: the
session is the browser profile's own cookie jar.

Every Gmail-specific trap encoded here was measured against the live UI (see PLAYBOOK.md):
  * content-visibility:auto leaves off-screen rows with EMPTY innerText  -> paint fix injected
  * background-tab throttling stalls hydration                            -> lifecycle+focus, then reload
  * the toolbar "Mark as read" button is inert to synthetic clicks        -> open-thread + back instead
  * the header select-all does not select the page                        -> per-row td.oZ-x3 clicks
  * a stale view reports the OLD result count                             -> reload before verifying
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
import time
import urllib.parse
import urllib.request

DEFAULT_CDP = "http://127.0.0.1:9240"

PAINT_FIX = """(()=>{if(window.__pf)return 1;window.__pf=1;
const s=document.createElement('style');
s.textContent='tr.zA,tr.zA *{content-visibility:visible!important;contain:none!important}';
document.head.appendChild(s);return 1})()"""

EXTRACT = r"""(()=>{const rows=[...document.querySelectorAll('tr.zA')];
return JSON.stringify(rows.map(r=>{const t=s=>{const e=r.querySelector(s);return e?e.innerText.trim():''};
const f=t('.yW span[email]')||t('.yW')||t('.zF'), s=t('.y6')||t('.bog');
return f&&s?{unread:r.classList.contains('zE'),from:f,
email:(r.querySelector('.yW span[email]')||{}).getAttribute?.('email')||'',
subj:s,snip:t('.y2').replace(/\s+/g,' '),date:t('.xW span')||t('.xW')}:null}).filter(Boolean))})()"""

SUMMARY = r"""(()=>{const t=(document.querySelector('[role=main]')||document.body).innerText;
const m=t.match(/[0-9,]+\s*[-\u2013]\s*[0-9,]+\s+of\s+[0-9,]+/);
if(/No messages matched|No matches|didn't match/i.test(t))return 'NONE';
return m?m[0].replace(/\s+/g,' '):'?'})()"""


class Gmail:
    def __init__(self, cdp: str = DEFAULT_CDP):
        self.base = cdp.rstrip("/")
        self.ws = None
        self._n = 0

    # ---- transport -------------------------------------------------------
    def _target(self):
        with urllib.request.urlopen(self.base + "/json/list", timeout=15) as r:
            targets = json.loads(r.read())
        pages = [t for t in targets
                 if t.get("type") == "page" and "mail.google.com" in t.get("url", "")]
        if not pages:
            raise SystemExit(
                "No Gmail tab found on %s. Run the browser launcher first:\n"
                "  python C:/Users/zerou/AppData/Local/hermes/scripts/"
                "worthlesspieceofshitbrowser.py" % self.base)
        return pages[0]

    def connect(self):
        from websockets.sync.client import connect
        t = self._target()
        self.ws = connect(t["webSocketDebuggerUrl"], max_size=None, open_timeout=20)
        return self

    def call(self, method, params=None, timeout=45):
        self._n += 1
        i = self._n
        self.ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv(timeout=timeout))
            if msg.get("id") == i:
                return msg.get("result", {})

    def js(self, expr, timeout=45):
        r = self.call("Runtime.evaluate",
                      {"expression": expr, "returnByValue": True, "awaitPromise": True}, timeout)
        return r.get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass

    # ---- page ops --------------------------------------------------------
    @staticmethod
    def search_url(query: str) -> str:
        q = urllib.parse.quote(query)
        return ("https://mail.google.com/mail/u/0/?"
                + urllib.parse.urlencode({"search": "all", "q": query})
                + "#search/" + q)

    def load(self, query: str, settle: float = 8.0) -> None:
        """Navigate to a committed search and make every row renderable."""
        self.js("location.href=" + json.dumps(self.search_url(query)))
        time.sleep(settle)
        self.call("Page.setWebLifecycleState", {"state": "active"})
        self.call("Emulation.setFocusEmulationEnabled", {"enabled": True})
        self.js("location.reload()")
        time.sleep(settle + 1)

    def rows(self):
        self.js(PAINT_FIX)
        time.sleep(0.4)
        return json.loads(self.js(EXTRACT) or "[]")

    def summary(self) -> str:
        return self.js(SUMMARY) or "?"

    def wait_committed(self, tries=8) -> str:
        for _ in range(tries):
            title = self.js("document.title") or ""
            if title.startswith("Search results"):
                return title
            time.sleep(1.5)
        return self.js("document.title") or ""

    # ---- actions ---------------------------------------------------------
    def open_first(self) -> bool:
        ok = self.js(r"""(()=>{const r=document.querySelectorAll('tr.zA')[0];
if(!r)return 'no';const s=r.querySelector('.y6')||r.querySelector('td.xY');
if(!s)return 'no';s.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,view:window}));
return 'opened'})()""")
        return ok == "opened"


def cmd_senders(g: Gmail, args):
    q = args.query or ("is:unread in:inbox" if args.all_tabs
                       else "is:unread category:primary in:inbox")
    g.load(q)
    g.wait_committed()
    rows = [r for r in g.rows() if r["unread"]]
    print("query      :", q)
    print("committed  :", g.wait_committed())
    print("pane       :", g.summary())
    print("rows read  :", len(rows))
    if not rows:
        print("\nNothing unread in that scope.")
        return
    by = collections.defaultdict(list)
    for r in rows:
        by[r["email"] or r["from"]].append(r)
    print(f"\n{len(rows)} unread from {len(by)} senders\n")
    for sender, items in sorted(by.items(), key=lambda kv: -len(kv[1])):
        subj = items[0]["subj"][:64]
        print(f"  {len(items):3d}  {sender[:44]:44s}  e.g. {subj}")
    if len(rows) < sum(1 for r in rows):
        pass


def cmd_list(g: Gmail, args):
    q = f"is:unread from:{args.sender} {args.query or ''}".strip()
    g.load(q)
    print("query:", q, "|", g.wait_committed(), "| pane:", g.summary())
    rows = g.rows()
    print(f"{len(rows)} message(s)\n")
    for i, r in enumerate(rows, 1):
        print(f"{i:2d}. [{r['date'][:12]:12s}] {r['from'][:26]:26s} | {r['subj'][:70]}")
        if r["snip"]:
            print(f"     {r['snip'][:100]}")


def cmd_mark_read(g: Gmail, args):
    q = f"is:unread from:{args.sender} {args.query or ''}".strip()
    g.load(q)
    before = g.summary()
    rows = [r for r in g.rows() if r["unread"]]
    print("query      :", q)
    print("pane before:", before)
    print("to mark    :", len(rows), "message(s)")
    for r in rows[:12]:
        print(f"   - [{r['date'][:11]:11s}] {r['subj'][:66]}")
    if len(rows) > 12:
        print(f"   ... and {len(rows)-12} more")
    if not rows:
        print("\nNothing to do.")
        return
    if not args.confirm:
        print("\nDRY RUN - nothing changed. Re-run with --confirm to apply.")
        return
    # deterministic path: open each thread (marks read), then return
    done = 0
    for _ in range(min(len(rows) + 3, 200)):
        g.js(PAINT_FIX)
        if not g.js("document.querySelectorAll('tr.zA').length"):
            break
        if not g.open_first():
            break
        time.sleep(3.0)
        g.js("history.back()")
        time.sleep(3.0)
        done += 1
    print(f"\nopened {done} thread(s) to clear the unread flag")
    # verify from a fresh load: a stale view reports the old count
    g.load(q)
    after = g.summary()
    print("pane after :", after)
    if after == "NONE":
        print("VERIFIED: no unread mail remains from", args.sender)
    else:
        print("NOT CLEARED - still unread:", after)
        sys.exit(1)


def main(argv=None):
    p = argparse.ArgumentParser(description="Deterministic Gmail control over CDP")
    p.add_argument("--cdp", default=DEFAULT_CDP)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("senders", help="group unread mail by sender (read-only)")
    s.add_argument("--query", default="")
    s.add_argument("--all-tabs", action="store_true",
                   help="whole inbox incl. Promotions/Updates, not just Primary")
    s.set_defaults(fn=cmd_senders)

    l = sub.add_parser("list", help="list one sender's unread mail (read-only)")
    l.add_argument("--from", dest="sender", required=True)
    l.add_argument("--query", default="")
    l.set_defaults(fn=cmd_list)

    m = sub.add_parser("mark-read", help="mark one sender's unread mail read")
    m.add_argument("--from", dest="sender", required=True)
    m.add_argument("--query", default="")
    m.add_argument("--confirm", action="store_true",
                   help="actually apply; without it this is a dry run")
    m.set_defaults(fn=cmd_mark_read)

    args = p.parse_args(argv)
    g = Gmail(args.cdp).connect()
    try:
        args.fn(g, args)
    finally:
        g.close()


if __name__ == "__main__":
    main()
