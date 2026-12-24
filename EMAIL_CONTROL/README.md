# EMAIL_CONTROL

Deterministic playbooks for **reading and clearing email with an agent** — Gmail and Yahoo — driven by
one of three transports:

| transport | what it is | use when |
|---|---|---|
| **CDP on the agent Chrome profile** (`127.0.0.1:9240`) | `chrome-agent-profile`, the profile that is already signed in | default. Full DOM access, exact selectors, fastest |
| **opencode `browse`** | CLI that drives a *paired* browser by name (`browse navigate --browser eltonsmainchrome ...`) | when the user names a specific paired browser, or the CDP port is not exposed |
| **BrowserOS neo** (MCP `127.0.0.1:9010`) | separate browser with its own profile, 25 MCP tools | when neo is the only signed-in surface, or for a second opinion on what a human sees |
| **BrowserOS Chromium** (CDP `127.0.0.1:9100` / MCP `127.0.0.1:9200/mcp`) | the BrowserOS browser's own CDP endpoint and its 24-tool MCP server, both verified live 2026-12-24 | when the Gmail tab lives in BrowserOS; `gmail/gmail_read_helpers.py` drives both with one API |

## The one rule that matters

> **Reading is safe. Writing needs a confirmation gate.**
> An agent may enumerate unread mail and summarise it by sender at any time. It may **only** mark mail read
> after the user confirms a *named sender* in a *named scope*, and it must verify the change afterwards by
> re-reading the count — never by trusting that a click "worked".

The second rule, learned the expensive way: **a click that returns OK is not a state change.** In Gmail the
toolbar "Mark as read" button ignores both `element.click()` and synthetic CDP mouse events; in neo, `act`
answering `ok` only means input was dispatched. Always verify with a fresh read.

## Layout

```
EMAIL_CONTROL/
  README.md            <- this file: transports, the confirmation gate
  PROMPTS.md           <- copy-paste prompt templates (summarise / confirm / clear)
  gmail/
    PLAYBOOK.md        <- the verified end-to-end flow, with measured traps
    DOM_REFERENCE.md   <- selectors, unread flag, and what does NOT work
    email_control_gmail.py
    PLAYBOOK_BROWSEROS_MCP.md  <- BrowserOS MCP (9200/mcp) + CDP (9100) transport notes
    gmail_read_helpers.py     <- read-side helpers (summary / read / gated mark / category) over either endpoint
  yahoo/
    PLAYBOOK.md        <- flow + verification status (see the banner in that file)
    DOM_REFERENCE.md
    email_control_yahoo.py
```

**BrowserOS lane.** `gmail/gmail_read_helpers.py` is a dependency-light (stdlib
+ websockets) read-side driver for the Gmail tab in BrowserOS: it works over
that browser's own CDP endpoint (`http://127.0.0.1:9100`, the default) *or*
its MCP server (`http://127.0.0.1:9200/mcp`, pass the URL and it switches
transports), or reuses the `Gmail` class from `email_control_gmail.py`.
`gmail_inbox_summary()` lists unread inbox mail; `gmail_read_message()` opens
a matched thread (read-only only when the message is already read — opening
an unread thread marks it read, and the result says so); `gmail_mark()`
refuses to change anything without `confirm=True` and re-verifies by reloading;
`gmail_switch_category()` flips the Primary/Promotions/Social/Updates tab.
`gmail/PLAYBOOK_BROWSEROS_MCP.md` records the MCP session handling, the
`evaluate` traps and the Gmail DOM facts both transports rely on.

## Start here

```bash
# 1. who is sending me unread mail, right now (read-only, no side effects)
python EMAIL_CONTROL/gmail/email_control_gmail.py senders

# 2. summarise one sender's unread mail (read-only)
python EMAIL_CONTROL/gmail/email_control_gmail.py list --from ladders.com

# 3. AFTER the user confirms — mark that sender's unread mail read
python EMAIL_CONTROL/gmail/email_control_gmail.py mark-read --from ladders.com --confirm
```

`mark-read` refuses to run without `--confirm`, prints what it is about to touch, and re-reads the search
afterwards to prove the count dropped.

## Credential discipline

Nothing in this folder contains, reads, or asks for a password, API key, cookie or app-password.
All three transports act through a browser profile that the human already signed in; the session is the
browser's own cookie jar and never leaves it. If a page shows a login screen, **stop and ask the human** —
never type credentials, and never export cookies to a file or a command line.
