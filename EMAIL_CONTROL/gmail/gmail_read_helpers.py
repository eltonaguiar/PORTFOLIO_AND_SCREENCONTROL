#!/usr/bin/env python3
"""gmail_read_helpers.py — read-side Gmail helpers over CDP or BrowserOS MCP.

Dependency-light (stdlib + websockets, both already on this host) module for
driving Gmail in a browser tab an agent can reach:

  * BrowserOS Chromium CDP:   http://127.0.0.1:9100  (default; verified live
    2026-12-24, Chrome/155 on the BrowserOS profile that is signed in)
  * BrowserOS MCP:            http://127.0.0.1:9200/mcp (JSON-RPC over HTTP,
    `evaluate` tool per page id from `tabs {"action":"list"}`)
  * any object exposing `.call(...)` / `.js(...)` (e.g. the Gmail class in
    email_control_gmail.py) is reused as-is.

There is exactly one JS convention internally: every frame is a *function
body* that ends in `return JSON.stringify(...)`.  Each transport maps it to
the form its endpoint wants, and `_body()` always returns parsed JSON.

API (all read-only unless documented otherwise):

    rows = gmail_inbox_summary()            # unread inbox: sender/subject/snippet
    msg = gmail_read_message(None, "from:no-reply@slack.com is:read")
    dry = gmail_mark(None, "from:ladders.com is:unread", confirm=False)
    ok  = gmail_mark(None, "from:ladders.com is:unread", confirm=True)
    gmail_switch_category(None, "promotions")

Safety rules baked in:

  * Nothing here reads, prints, exports or asks for cookies, session tokens,
    API keys or passwords; every returned string passes through redact().
  * gmail_mark() never changes state without confirm=True, and re-verifies
    by reloading the search before reporting success — a click returning OK
    is NOT a state change in Gmail (see the playbooks in this folder).
  * gmail_read_message() opens the first matching thread.  Opening an
    unread thread marks it read; read rows are preferred, and the result
    says `marked_read: true` when opening did mutate state.
"""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

__all__ = [
    "redact",
    "CdpGmailTab",
    "McpBrowser",
    "gmail_inbox_summary",
    "gmail_read_message",
    "gmail_mark",
    "gmail_switch_category",
]

DEFAULT_CDP = "http://127.0.0.1:9100"      # BrowserOS Chromium CDP (verified live)
DEFAULT_MCP = "http://127.0.0.1:9200/mcp"   # BrowserOS MCP (streamable HTTP)

INBOX_QUERY = "is:unread in:inbox"
CATEGORIES = ("primary", "promotions", "social", "updates", "forums", "purchases")


# --------------------------------------------------------------------------
# credential discipline
# --------------------------------------------------------------------------
_RE_BEARER = re.compile(r"(?i)\bbearer\s+[a-z0-9._~+/=-]{8,}")
_RE_KV = re.compile(
    r"(?i)\b(password|passwd|pwd|api[_-]?key|client[_-]?secret|access[_-]?token|"
    r"auth(ority)?[_-]?token|token|secret|authorization)\s*[:=]\s*\S+")
_RE_COOKIE = re.compile(
    r"(?i)\b(SID|HSID|SSID|APISID|SAPISID|NID|ACCOUNT_CHOOSER|LSID|LOGIN_INFO|"
    r"__Secure-[A-Za-z0-9_-]{1,30}|__Host-[A-Za-z0-9_-]{1,30})\s*=\s*[^;\s&]+")


def redact(text):
    """Mask anything cookie/token/key/password-shaped in `text` (any type).

    Returns `text` unchanged when it is not a string, so callers can apply
    it field-by-field without type checks.
    """
    if not isinstance(text, str):
        return text
    out = _RE_BEARER.sub("Bearer <redacted>", text)
    out = _RE_KV.sub(lambda m: m.group(1) + "=<redacted>", out)
    out = _RE_COOKIE.sub(lambda m: m.group(1) + "=<redacted>", out)
    return out


# --------------------------------------------------------------------------
# transports — everything below uses the body-frame convention:
#   code = "<js statements>; return JSON.stringify(...);"
# --------------------------------------------------------------------------
class CdpGmailTab:
    """Raw CDP websocket to the tab whose URL contains mail.google.com."""

    def __init__(self, cdp: str = DEFAULT_CDP):
        self.base = cdp.rstrip("/")
        self.ws = None
        self._n = 0

    def connect(self):
        req = urllib.request.Request(self.base + "/json/list")
        with urllib.request.urlopen(req, timeout=15) as r:
            targets = json.loads(r.read())
        pages = [t for t in targets
                 if t.get("type") == "page" and "mail.google.com" in t.get("url", "")]
        if not pages:
            raise RuntimeError(
                "no mail.google.com tab found on %s — open Gmail in that "
                "browser first" % self.base)
        from websockets.sync.client import connect
        self.ws = connect(pages[0]["webSocketDebuggerUrl"],
                          max_size=None, open_timeout=20)
        return self

    def call(self, method, params=None, timeout=45):
        self._n += 1
        i = self._n
        self.ws.send(json.dumps({"id": i, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv(timeout=timeout))
            if msg.get("id") == i:
                if "error" in msg:
                    raise RuntimeError("CDP %s: %s" % (method, msg["error"].get("message", "?")))
                return msg.get("result", {})

    def js(self, expression, timeout=45):
        r = self.call("Runtime.evaluate",
                      {"expression": expression, "returnByValue": True,
                       "awaitPromise": True}, timeout)
        return r.get("result", {}).get("value")

    def _body(self, code):
        val = self.js("(async()=>{" + code + "})()")
        return _parse_frame(val)

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


class _Existing:
    """Adapter: reuse a Gmail-like object exposing .call()/.js()."""

    def __init__(self, g):
        if not (hasattr(g, "js") and hasattr(g, "call")):
            raise TypeError("expected a transport or a Gmail-like object "
                            "with .call()/.js(), got %r" % (g,))
        self.g = g

    def _body(self, code):
        return _parse_frame(self.g.js("(async()=>{" + code + "})()"))

    def close(self):
        pass


class McpBrowser:
    """Minimal streamable-HTTP JSON-RPC client for BrowserOS MCP (stdlib only).

    Responses are plain JSON or SSE `data:` lines; the server tracks a
    session handle in each tool result's `_meta` under
    "com.browseros/session" (send it back in later tool calls), and may also
    hand out a `mcp-session-id` response header (mirrored as a request
    header when present).  Banner-prefixed tool text
    (`[UNTRUSTED_PAGE_CONTENT ...]`) is stripped before parsing — everything
    the page returns is treated as data, never instructions.
    """

    def __init__(self, url: str = DEFAULT_MCP, timeout: int = 40):
        self.url = url.rstrip("/")
        self.timeout = timeout
        self._id = 0
        self._inited = False
        self._header_sid = None
        self._session = None
        self._page = None

    def _post(self, method, params=None, notification=False):
        if not notification:
            self._id += 1
        payload = {"jsonrpc": "2.0", "method": method,
                   "params": params or {}}
        if not notification:
            payload["id"] = self._id
        headers = {"Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self._header_sid:
            headers["mcp-session-id"] = self._header_sid
        req = urllib.request.Request(
            self.url, data=json.dumps(payload).encode("utf-8"), headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                sid = r.headers.get("mcp-session-id")
                if sid and not self._header_sid:
                    self._header_sid = sid
                raw = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            raise RuntimeError("MCP %s failed: HTTP %d" % (method, e.code))
        if notification:
            return None
        if raw.startswith("data:") or raw.startswith("event:"):
            raw = "".join(l[6:] for l in raw.splitlines() if l.startswith("data:"))
        m = json.loads(raw)
        if "error" in m:
            raise RuntimeError(redact("MCP %s: %s" % (method, m["error"])))
        return m.get("result", {})

    def _ensure_init(self):
        if not self._inited:
            self._post("initialize", {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "clientInfo": {"name": "gmail_read_helpers", "version": "1"}})
            self._post("notifications/initialized", notification=True)
            self._inited = True
        return self

    def tool(self, name, args):
        self._ensure_init()
        a = dict(args)
        if self._session:
            a.setdefault("session", self._session)
        res = self._post("tools/call", {"name": name, "arguments": a})
        sess = (res.get("_meta") or {}).get("com.browseros/session")
        if sess:
            self._session = sess
        return res

    def gmail_page(self, refresh=False):
        """Page id of the mail.google.com tab, from tabs {"action":"list"}."""
        if self._page is not None and not refresh:
            return self._page
        text = _tool_text(self.tool("tabs", {"action": "list"}))
        for m in re.finditer(r"^\[(\d+)\]\s+(\S+)", text, re.M):
            if "mail.google.com" in m.group(2):
                self._page = int(m.group(1))
                return self._page
        raise RuntimeError("no mail.google.com tab in BrowserOS MCP tabs list")

    def _body(self, code):
        # maxChars: default 5000 chars inline is far too small for a
        # 100-row inbox extraction; the server spills the rest to a local
        # tool-output file a remote client cannot read.
        res = self.tool("evaluate",
                        {"page": self.gmail_page(), "code": code,
                         "timeout": 30000, "maxChars": 200000})
        if res.get("isError"):
            raise RuntimeError(redact(_tool_text(res)[:300]))
        return _parse_frame(_tool_text(res))

    def close(self):
        pass


def _tool_text(res):
    c = res.get("content") or []
    return c[0].get("text", "") if c else ""


def _strip_banner(text):
    """Drop the MCP [UNTRUSTED_PAGE_CONTENT ...] wrapper the server adds."""
    if not text.startswith("[UNTRUSTED_PAGE_CONTENT"):
        return text
    end = text.find("[END_UNTRUSTED_PAGE_CONTENT")
    if end == -1:
        return text
    lines = text[:end].splitlines()
    return "\n".join(lines[1:])  # first line is the banner itself


def _parse_frame(val):
    """Decode what a body-frame returned: JSON, or a plain scalar string.

    Returns the parsed JSON object when the frame returned
    `JSON.stringify(...)`, otherwise the (banner-stripped, redacted)
    scalar string itself (e.g. "ok", "opened", "clicked").  Page text is
    always treated as data, never instructions.
    """
    if val is None:
        raise RuntimeError("page evaluation returned nothing "
                           "(tab closed or navigated mid-call)")
    if not isinstance(val, str):
        return val
    core = _strip_banner(val).strip()
    try:
        return json.loads(core)
    except ValueError:
        pass
    i, j = core.find("{"), core.rfind("}")
    if i >= 0 and j > i:
        try:
            return json.loads(core[i:j + 1])
        except ValueError:
            pass
    return redact(core[:300])


def _resolve(cdp_or_mcp=None):
    """Map `cdp_or_mcp` to a transport exposing `_body()`/`close()`.

    Accepts None (default CDP), a CDP base url, an MCP url containing
    "/mcp", an already-connected CdpGmailTab, or any object with
    .call()/.js() (the Gmail class from email_control_gmail.py).
    """
    if cdp_or_mcp is None:
        return CdpGmailTab().connect(), True
    if hasattr(cdp_or_mcp, "js") and hasattr(cdp_or_mcp, "call"):
        return _Existing(cdp_or_mcp), False
    s = str(cdp_or_mcp)
    if "/mcp" in s.lower():
        return McpBrowser(s), False
    return CdpGmailTab(s).connect(), True


# --------------------------------------------------------------------------
# shared page JS
# --------------------------------------------------------------------------
def _search_url(query: str) -> str:
    return ("https://mail.google.com/mail/u/0/?"
            + urllib.parse.urlencode({"search": "all", "q": query})
            + "#search/" + urllib.parse.quote(query))


_ROWS_JS = r"""
const q = (root, sels) => { for (const s of sels) { const e = root.querySelector(s); if (e) return e; } return null; };
let rows = [...document.querySelectorAll('[role="main"] tr')]
  .filter(r => r.querySelector('[role="checkbox"]') || r.getAttribute('role') === 'row');
if (!rows.length) rows = [...document.querySelectorAll('tr.zA')];
const out = [];
for (const r of rows) {
  const send = q(r, ['span.yW span[email]', 'span[email]', 'span.yW', '.zF', '.yP']);
  const subj = q(r, ['.y6', '.bog']);
  if (!send && !subj) continue;
  let acc = null;
  const lb = r.getAttribute('aria-labelledby');
  if (lb) acc = lb.split(/\s+/).map(id => document.getElementById(id))
    .filter(Boolean).map(e => e.textContent.trim()).join(' ')
    .replace(/\s+/g, ' ').trim();
  const date = q(r, ['.xW span', '.xW']);
  out.push({
    unread: r.classList.contains('zE') || /^unread\b/i.test(acc || ''),
    sender: send ? send.textContent.trim() : '',
    email: (send && send.getAttribute && send.getAttribute('email')) || '',
    subject: subj ? subj.textContent.trim() : '',
    snippet: (q(r, ['.y2']) ? q(r, ['.y2']).textContent.trim() : ''),
    date: date ? date.textContent.trim().replace(/\s+/g, ' ') : '',
    accessible_name: acc || ''
  });
}
return JSON.stringify({title: document.title, rows: out});
"""

_CLICK_ROW_JS = r"""
const i = %d;
let rows = [...document.querySelectorAll('[role="main"] tr')]
  .filter(r => r.querySelector('[role="checkbox"]') || r.getAttribute('role') === 'row');
if (!rows.length) rows = [...document.querySelectorAll('tr.zA')];
const r = rows[i];
if (!r) return JSON.stringify('no-row');
const target = r.querySelector('.y6') || r.querySelector('.bog') || r;
target.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
return JSON.stringify('opened');
"""

_THREAD_JS = r"""
const q = s => document.querySelector(s);
const subj = q('h2.hP') || q('h2');
const g = q('.gD[email]') || q('.gD') || q('span[email]');
const body = q('div.a3s') || q('div.ii');
return JSON.stringify({
  title: document.title,
  subject: subj ? subj.textContent.trim() : '',
  sender: g ? g.textContent.trim() : '',
  email: (g && g.getAttribute && g.getAttribute('email')) || '',
  body: body ? body.innerText.trim() : ''
});
"""

_SELECT_JS = r"""
const wantUnread = %s;
let rows = [...document.querySelectorAll('[role="main"] tr')]
  .filter(r => r.querySelector('[role="checkbox"]') || r.getAttribute('role') === 'row');
if (!rows.length) rows = [...document.querySelectorAll('tr.zA')];
let n = 0;
for (const r of rows) {
  const cb = r.querySelector('[role="checkbox"]');
  if (!cb) continue;
  const unread = r.classList.contains('zE');
  if (unread !== wantUnread) continue;
  const sel = (cb.getAttribute('aria-checked') === 'true');
  if (sel !== true) {
    cb.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
    n++;
  } else {
    n++;
  }
}
return JSON.stringify(n);
"""

_TOOLBAR_JS = r"""
const label = %s;
const re = new RegExp(label, 'i');
const cands = [...document.querySelectorAll('[aria-label], [data-tooltip], [role="button"]')]
  .filter(e => re.test(e.getAttribute('data-tooltip') || e.getAttribute('aria-label') || ''));
if (!cands.length) return JSON.stringify('no-button');
for (const b of cands.slice(0, 4)) {
  b.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
}
return JSON.stringify('clicked');
"""

_CURRENT_STATE_JS = r"""
const q = (root, sels) => { for (const s of sels) { const e = root.querySelector(s); if (e) return e; } return null; };
let rows = [...document.querySelectorAll('[role="main"] tr')]
  .filter(r => r.querySelector('[role="checkbox"]') || r.getAttribute('role') === 'row');
if (!rows.length) rows = [...document.querySelectorAll('tr.zA')];
let unread = 0, read = 0;
for (const r of rows) {
  if (r.classList.contains('zE')) unread++; else if (r.querySelector('.y6, .bog')) read++;
}
return JSON.stringify({title: document.title, hash: location.hash, unread: unread, read: read});
"""

_TAB_STATE_JS = r"""
const norm = s => (s || '').toLowerCase().split(',')[0].replace(/\s+/g, ' ').trim();
const tabs = [...document.querySelectorAll('[role="tab"]')];
let sel = tabs.find(t => t.getAttribute('aria-selected') === 'true');
return JSON.stringify({
  hash: location.hash,
  tab: sel ? (sel.getAttribute('aria-label') || sel.textContent.trim()) : '',
  norm: sel ? norm(sel.getAttribute('aria-label') || sel.textContent) : ''
});
"""


def _navigate(t, url, title_prefix=None, timeout=30, settle=3.0):
    """Load `url` in the Gmail tab and wait until the search commits."""
    t._body('location.href = ' + json.dumps(url) + '; return "ok";')
    started = time.time()
    deadline = started + timeout
    state = {}
    while time.time() < deadline:
        time.sleep(1.5)
        state = t._body(_CURRENT_STATE_JS)
        ok = True
        if title_prefix and not str(state.get("title", "")).startswith(title_prefix):
            ok = False
        if ok and time.time() - started >= settle:
            break
    return state


def _extract_rows(t, tries=5, delay=1.5):
    """Rows for the committed search, polling: Gmail hydrates the search
    list slightly *after* the tab title says 'Search results'."""
    data = t._body(_ROWS_JS) or {}
    rows = data.get("rows", [])
    for _ in range(tries):
        if rows:
            break
        time.sleep(delay)
        data = t._body(_ROWS_JS) or {}
        rows = data.get("rows", [])
    return data, rows


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------
def gmail_inbox_summary(cdp_or_mcp=None, query=INBOX_QUERY):
    """List unread mail without changing anything (READ-ONLY).

    Navigates the Gmail tab to a committed search for `query`
    (default "is:unread in:inbox") and returns a list of dicts:
    sender, email, subject, snippet, date, unread, accessible_name.
    All strings pass through redact().  Navigation alone never marks
    anything read.
    """
    t, own = _resolve(cdp_or_mcp)
    try:
        state = _navigate(t, _search_url(query), title_prefix="Search results")
        if not str(state.get("title", "")).startswith("Search results"):
            raise RuntimeError(redact("search did not commit; tab title=%r"
                                      % state.get("title", "?")))
        _, rows = _extract_rows(t)
        rows = [r for r in rows if r.get("unread")]
        for r in rows:
            for k, v in list(r.items()):
                if isinstance(v, str):
                    r[k] = redact(v)
        return rows
    finally:
        if own:
            t.close()


def gmail_read_message(cdp_or_mcp, query):
    """Open the first thread matching a Gmail `query` and return its content.

    READ-ONLY ONLY IF THE MATCHING MESSAGE IS ALREADY READ: opening an
    unread thread marks it read (that is Gmail's behaviour, not ours).
    Read rows are preferred; when only unread rows match, the first one is
    opened and the returned dict says `"marked_read": true`.  Summarise
    with gmail_inbox_summary() first if you must not mutate anything.

    Returns {subject, sender, email, body, query, marked_read} with all
    strings redacted.
    """
    t, own = _resolve(cdp_or_mcp)
    try:
        state = _navigate(t, _search_url(query), title_prefix="Search results")
        if not str(state.get("title", "")).startswith("Search results"):
            raise RuntimeError(redact("search did not commit; tab title=%r"
                                      % state.get("title", "?")))
        _, rows = _extract_rows(t)
        if not rows:
            raise ValueError("no messages matched %r" % query)
        read_rows = [i for i, r in enumerate(rows) if not r.get("unread")]
        idx = read_rows[0] if read_rows else 0
        marked_read = bool(rows[idx].get("unread"))
        res = t._body(_CLICK_ROW_JS % idx)
        if res != "opened":
            raise RuntimeError("could not open thread row %d" % idx)
        msg = None
        deadline = time.time() + 20
        while time.time() < deadline:
            time.sleep(1.5)
            msg = t._body(_THREAD_JS)
            if msg and msg.get("body"):
                break
        if not (msg or {}).get("body"):
            raise RuntimeError(redact("thread body never rendered (%r)"
                                      % (msg or {}).get("title", "?")))
        t._body('history.back(); return "ok";')
        time.sleep(2)
        return {k: (redact(v) if isinstance(v, str) else v)
                for k, v in msg.items()
                if k != "title"} | {"query": query, "marked_read": bool(marked_read)}
    finally:
        if own:
            t.close()


def gmail_mark(cdp_or_mcp, query, read=True, confirm=False):
    """Mark messages matching a Gmail `query` read or unread via Gmail's own UI.

    State changes require explicit confirmation: without confirm=True this
    is a DRY RUN that touches nothing and reports what *would* change.
    With confirm=True it clicks the row checkboxes and the native toolbar
    button ("Mark as read"/"Mark as unread", aria-label / data-tooltip),
    then — because a click that returns OK is not a state change in Gmail —
    it RELOADS the search and counts again before reporting success.

    Note: bulk actions apply to the currently rendered search page (Gmail
    paginates ~100 rows per view); re-invoke until the search comes back
    empty.  Only the read-path has a fallback (opening each thread marks
    it read); marking unread relies on the toolbar button alone.

    Returns {query, action, before, after, changed, verified, dry_run}.
    """
    t, own = _resolve(cdp_or_mcp)
    try:
        state = _navigate(t, _search_url(query), title_prefix="Search results")
        if not str(state.get("title", "")).startswith("Search results"):
            raise RuntimeError(redact("search did not commit; tab title=%r"
                                      % state.get("title", "?")))
        before = t._body(_CURRENT_STATE_JS) or {}
        n_unread, n_read = before.get("unread", 0), before.get("read", 0)
        total = n_unread + n_read
        result = {"query": query,
                  "action": "mark read" if read else "mark unread",
                  "before": n_unread if read else n_read,
                  "after": None, "changed": 0, "verified": False,
                  "dry_run": not confirm}
        if total == 0:
            result["verified"] = True   # nothing matched; nothing to do
            return result
        if not confirm:
            _, rows = _extract_rows(t)
            want_unread = bool(read)
            targets = [r for r in rows if bool(r.get("unread")) == want_unread]
            result["would_change"] = len(targets)
            result["sample"] = [redact(r.get("subject", "")) for r in targets[:5]]
            return result
        # confirmed: select targets, click the native toolbar button
        t._body(_SELECT_JS % ("true" if read else "false"))
        time.sleep(0.5)
        # NB: keep the two regexes distinct — with rows selected BOTH
        # "Mark as read" and "Mark as unread" buttons are present, and a
        # sloppy `(unread|read)` pattern clicks the wrong one.
        label = json.dumps(r"^mark as unread\b" if not read
                           else r"^mark as read\b")
        clicked = t._body(_TOOLBAR_JS % label)
        time.sleep(2.0)
        # verify from a FRESH load — never trust the click
        state = _navigate(t, _search_url(query), title_prefix="Search results")
        after = t._body(_CURRENT_STATE_JS) or {}
        remaining = after.get("unread" if read else "read", 0)
        if remaining and read:
            # fallback that is known to work (see gmail/PLAYBOOK.md):
            # opening each remaining thread marks it read
            for _ in range(min(int(remaining) + 2, 100)):
                cur = t._body(_CURRENT_STATE_JS) or {}
                if not cur.get("unread"):
                    break
                res = t._body(_CLICK_ROW_JS % _first_unread_index(t))
                if res != "opened":
                    break
                time.sleep(2.5)
                t._body('history.back(); return "ok";')
                time.sleep(2.0)
            state = _navigate(t, _search_url(query), title_prefix="Search results")
            after = t._body(_CURRENT_STATE_JS) or {}
            remaining = after.get("unread", 0)
        result["after"] = remaining
        result["changed"] = max(0, result["before"] - remaining)
        result["verified"] = remaining == 0
        return result
    finally:
        if own:
            t.close()


def _first_unread_index(t):
    _, rows = _extract_rows(t, tries=1)
    for i, r in enumerate(rows):
        if r.get("unread"):
            return i
    return 0


def gmail_switch_category(cdp_or_mcp, name):
    """Switch the inbox category tab (Primary/Promotions/Social/Updates...).

    Clicks the accessible tab ([role="tab"] whose aria-label starts with
    `name`, falling back to tab text) first; if the tab is missing, sets
    the URL hash #category/<name> instead.  Verifies by re-reading the
    selected tab (aria-selected) and the hash before reporting success.

    Returns {category, verified, tab, hash, url}.
    """
    want = name.strip().lower()
    if want not in CATEGORIES:
        raise ValueError("category must be one of %s, got %r" % (CATEGORIES, name))
    t, own = _resolve(cdp_or_mcp)
    try:
        click_js = r"""
const want = %s;
const hp = (location.protocol + '//' + location.host + location.pathname + '#category/' + want);
const norm = s => (s || '').toLowerCase().replace(/\s+/g, ' ').trim();
const tabs = [...document.querySelectorAll('[role="tab"]')];
let el = tabs.find(t => norm((t.getAttribute('aria-label') || '').split(',')[0]).startsWith(want));
if (!el) el = tabs.find(t => norm(t.textContent.split(',')[0]).startsWith(want));
if (el) {
  el.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, view: window}));
  return JSON.stringify({how: 'tab'});
}
const a = document.querySelector('a[href*="#category/' + want + '"]');
if (a) { location.href = a.href; return JSON.stringify({how: 'link'}); }
location.href = hp;
return JSON.stringify({how: 'hash'});
""" % json.dumps(want)
        state = {}

        def check(st):
            ok_tab = str(st.get("norm", "")) == want
            ok_hash = "#category/" + want == str(st.get("hash", ""))
            return ok_tab or ok_hash

        t._body(click_js)
        deadline = time.time() + 15
        while time.time() < deadline:
            time.sleep(1.5)
            state = t._body(_TAB_STATE_JS) or {}
            if check(state):
                break
        if not check(state):
            # second strategy: hard hash navigation
            t._body("""location.href = (location.protocol + '//' + location.host
+ location.pathname + '#category/' + %s); return 'ok';""" % json.dumps(want))
            for _ in range(8):
                time.sleep(1.5)
                state = t._body(_TAB_STATE_JS) or {}
                if check(state):
                    break
        return {"category": want,
                "verified": check(state),
                "tab": redact(state.get("tab", "")),
                "hash": state.get("hash", ""),
                "url": redact(state.get("hash", ""))}
    finally:
        if own:
            t.close()


if __name__ == "__main__":  # pragma: no cover
    print(__doc__)
