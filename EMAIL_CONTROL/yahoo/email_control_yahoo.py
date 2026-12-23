#!/usr/bin/env python3
"""Yahoo Mail control over CDP (agent Chrome profile, port 9240).

    python email_control_yahoo.py senders [--query Q]
    python email_control_yahoo.py list    --from SENDER
    python email_control_yahoo.py mark-read --from SENDER [--confirm]

STATUS: the row extraction and search commit follow the documented Yahoo DOM. The mark-read path is
UNVERIFIED against a live Yahoo session - it is written as open-thread-and-return, which is the most
conservative mechanism (an opened message is marked read by Yahoo's own UI), and it always re-reads the
count afterwards. Read ../yahoo/PLAYBOOK.md section 5 before relying on it.

No credentials are read, stored or printed; the session is the browser profile's own cookies.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
import urllib.parse
import urllib.request

DEFAULT_CDP = "http://127.0.0.1:9240"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


class Yahoo:
    def __init__(self, cdp: str = DEFAULT_CDP):
        self.base = cdp.rstrip("/")
        self.ws = None
        self._n = 0

    def connect(self):
        from websockets.sync.client import connect
        with urllib.request.urlopen(self.base + "/json/list", timeout=15) as r:
            targets = json.loads(r.read())
        pages = [t for t in targets
                 if t.get("type") == "page" and "mail.yahoo.com" in t.get("url", "")]
        if not pages:
            raise SystemExit(
                "No Yahoo Mail tab on %s. Open one with:\n"
                "  curl -X PUT '%s/json/new?%s'"
                % (self.base, self.base,
                   urllib.parse.quote("https://mail.yahoo.com/", safe="")))
        self.ws = connect(pages[0]["webSocketDebuggerUrl"], max_size=None, open_timeout=20)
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
        return self.call("Runtime.evaluate",
                         {"expression": expr, "returnByValue": True,
                          "awaitPromise": True}, timeout).get("result", {}).get("value")

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass

    @staticmethod
    def search_url(q: str) -> str:
        return "https://mail.yahoo.com/n/search/keyword=" + urllib.parse.quote(q)

    def load(self, q: str, settle: float = 7.0):
        self.js("location.href=" + json.dumps(self.search_url(q)))
        time.sleep(settle)
        return self.js("location.href") or ""

    @staticmethod
    def _parse(row_text: str) -> dict:
        lines = [l.strip() for l in row_text.splitlines() if l.strip()]
        sender = lines[0] if lines else ""
        m = EMAIL_RE.search(row_text)
        return {
            "from": re.sub(r"<.*?>", "", sender).strip()[:60],
            "email": m.group(0) if m else "",
            "text": " | ".join(lines)[:400],
        }

    def rows(self):
        raw = self.js(r"""JSON.stringify(
[...document.querySelectorAll('div[data-test-id="message-list-item"]')]
 .map(r=>r.innerText))""") or "[]"
        return [self._parse(t) for t in json.loads(raw) if t.strip()]

    def summary(self):
        """Best effort: Yahoo does not have Gmail's N-M of K marker reliably."""
        return self.js(r"""(()=>{const t=document.body.innerText;
const m=t.match(/[0-9,]+\s*[-\u2013]\s*[0-9,]+\s+of\s+[0-9,]+/);
if(/no (messages|conversations|results)/i.test(t))return 'NONE';
return m?m[0].replace(/\s+/g,' '):'?'})()""") or "?"


def cmd_senders(y: Yahoo, a):
    q = a.query or "is:unread"
    url = y.load(q)
    print("query:", q)
    print("url  :", url[:100])
    if "/messages/" in url:
        print("NOTE: single match redirected straight to a thread, not a result list.")
        return
    rows = y.rows()
    print("pane :", y.summary(), "| rows:", len(rows))
    by = collections.defaultdict(list)
    for r in rows:
        by[r["email"] or r["from"]].append(r)
    print(f"\n{len(rows)} row(s) across {len(by)} sender(s)\n")
    for k, v in sorted(by.items(), key=lambda kv: -len(kv[1])):
        print(f"  {len(v):3d}  {k[:46]:46s}  {v[0]['text'][:70]}")


def cmd_list(y: Yahoo, a):
    q = f"from:{a.sender}" + (" " + a.query if a.query else "")
    y.load(q)
    rows = y.rows()
    print("pane:", y.summary(), "| rows:", len(rows))
    for i, r in enumerate(rows, 1):
        print(f"{i:2d}. {r['text'][:160]}")


def cmd_mark_read(y: Yahoo, a):
    q = f"from:{a.sender}" + (" " + a.query if a.query else "")
    y.load(q)
    before = y.summary()
    rows = y.rows()
    print("query      :", q)
    print("pane before:", before)
    print("to mark    :", len(rows))
    for r in rows[:10]:
        print("   -", r["text"][:110])
    if not rows:
        print("nothing to do")
        return
    if not a.confirm:
        print("\nDRY RUN - nothing changed. Re-run with --confirm to apply.")
        return
    done = 0
    for _ in range(len(rows) + 2):
        ok = y.js(r"""(()=>{const r=document.querySelectorAll('div[data-test-id="message-list-item"]')[0];
if(!r)return 'no';const l=r.querySelector('[role=link]')||r;l.click();return 'opened'})()""")
        if ok != "opened":
            break
        time.sleep(4)
        y.js("history.back()")
        time.sleep(4)
        done += 1
    print(f"\nopened {done} thread(s)")
    y.load(q)
    after = y.summary()
    print("pane after :", after)
    if after == "NONE" or after == "?":
        print("CHECK MANUALLY: Yahoo's count marker is unreliable; open the search and confirm.")
    else:
        print("still showing:", after)


def main(argv=None):
    p = argparse.ArgumentParser(description="Yahoo Mail control over CDP (mark-read unverified)")
    p.add_argument("--cdp", default=DEFAULT_CDP)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("senders"); s.add_argument("--query", default="")
    s.set_defaults(fn=cmd_senders)
    l = sub.add_parser("list"); l.add_argument("--from", dest="sender", required=True)
    l.add_argument("--query", default=""); l.set_defaults(fn=cmd_list)
    m = sub.add_parser("mark-read"); m.add_argument("--from", dest="sender", required=True)
    m.add_argument("--query", default=""); m.add_argument("--confirm", action="store_true")
    m.set_defaults(fn=cmd_mark_read)

    a = p.parse_args(argv)
    y = Yahoo(a.cdp).connect()
    try:
        a.fn(y, a)
    finally:
        y.close()


if __name__ == "__main__":
    main()
