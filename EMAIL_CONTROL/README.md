# EMAIL_CONTROL

Deterministic playbooks for **reading and clearing email with an agent** — Gmail and Yahoo — driven by
one of three transports:

| transport | what it is | use when |
|---|---|---|
| **CDP on the agent Chrome profile** (`127.0.0.1:9240`) | `chrome-agent-profile`, the profile that is already signed in | default. Full DOM access, exact selectors, fastest |
| **opencode `browse`** | CLI that drives a *paired* browser by name (`browse navigate --browser eltonsmainchrome ...`) | when the user names a specific paired browser, or the CDP port is not exposed |
| **BrowserOS neo** (MCP `127.0.0.1:9010`) | separate browser with its own profile, 25 MCP tools | when neo is the only signed-in surface, or for a second opinion on what a human sees |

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
  yahoo/
    PLAYBOOK.md        <- flow + verification status (see the banner in that file)
    DOM_REFERENCE.md
    email_control_yahoo.py
```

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
