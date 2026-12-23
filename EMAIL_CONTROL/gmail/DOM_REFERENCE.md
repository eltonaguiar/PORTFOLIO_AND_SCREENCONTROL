# Gmail DOM reference

All selectors below were exercised against the live Gmail UI on 2026-12-23. `✔` = works, `✘` = measured as
inert (do not spend time on it again). Nothing here needs credentials.

## Message list

| purpose | selector | notes |
|---|---|---|
| message row | `tr.zA` | identical markup in inbox, category tabs and search results |
| unread test | `row.classList.contains('zE')` | ✔ the only reliable flag; bold text is styling |
| sender display name | `.yW span[email]` | innerText |
| sender address | `.yW span[email]` → `getAttribute('email')` | ✔ full address |
| subject | `.y6`, fallback `.bog` | ✔ |
| snippet | `.y2` | ✔ collapse whitespace |
| date | `.xW span`, fallback `.xW` | ✔ relative for recent, absolute older |
| row checkbox cell | `td.oZ-x3` | ✔ JS `.click()` on the **cell** toggles selection |
| row checkbox span | `div[role=checkbox]` | ✘ clicking the span does nothing; use the cell |
| header select-all | `span.T-Jo.J-J5-JI.T-Jo-ayH` | ✘ reports `aria-checked="mixed"`, does not select the page |
| toolbar mark-as-read | `div[role=button][aria-label="Mark as read"]` | ✘ inert to `click()` **and** to `Input.dispatchMouseEvent` at its centre |

## Rendering traps

| symptom | cause | fix |
|---|---|---|
| 75 rows in the DOM, 1 with text | `content-visibility: auto` on off-screen rows | inject `tr.zA,tr.zA *{content-visibility:visible!important;contain:none!important}` |
| search returns one populated row | background tab throttling | `Page.setWebLifecycleState{active}` + `Emulation.setFocusEmulationEnabled{enabled:true}` then `location.reload()` |
| page looks empty right after navigation | `Page.navigate` returns before client render | poll `document.readyState` / title, then read |
| stale rows that do not match the URL | hash-only navigation did not commit | navigate with `?q=` **and** `#search/`, verify title `Search results - …` |

## State markers

| what | where |
|---|---|
| inbox unread count | `document.title` → `Inbox (N) - account - Gmail` |
| committed search | title starts with `Search results` |
| result range | `[role=main]` text → `1–N of M` (en dash U+2013) |
| genuine zero | `No messages matched your search` / `No matches` |
| selected count | body text → `N selected` |

## Actions

| action | mechanism | verified |
|---|---|---|
| read rows | `Runtime.evaluate` over `tr.zA` | ✔ |
| select a row | `row.querySelector('td.oZ-x3').click()` | ✔ 47/47 selected |
| mark one thread read | dispatch a real `MouseEvent('click')` on `.y6`, wait, `history.back()` | ✔ 47 → 36 after a batch |
| bulk mark read via toolbar | — | ✘ inert |
| change search | `location.href = <url with ?q= … #search/…>` | ✔ |

## Scope queries

```
is:unread category:primary in:inbox      # the number shown next to "Inbox"
is:unread in:inbox                       # every tab: measured 257 vs 75
is:unread from:some@domain.com           # per sender
is:unread from:(a.com OR b.com OR c.com) # per sender set
is:unread older_than:8d                  # bucket by age when a result set is too large to render
```

## Never

- Never read, export or print cookies. The session belongs to the browser profile.
- Never type a password, app password, 2FA code or API key into a page, and never accept one in chat.
- Never mark mail read without a named sender and an explicit confirmation.
