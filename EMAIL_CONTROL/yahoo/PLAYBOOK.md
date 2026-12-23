# Yahoo Mail playbook

> **Verification status:** the selectors and URL shapes below come from a previously verified session
> (recorded in the `worthlesspieceofshitbrowser` skill's `references/cdp-page-access.md`) and are used as-is
> here. The **mark-read path has not been executed against Yahoo in this session** — run the checklist in
> §5 before trusting it, and update this file with what actually happened. Gmail's equivalent
> (`../gmail/PLAYBOOK.md`) *is* measured end-to-end.

## 0. Transport

Yahoo mail is usually in a **different browser profile** from Gmail — often the user's everyday Chrome, which
is the one surface an agent must not drive. Prefer the agent profile if it is signed in to Yahoo; otherwise
ask the human which profile to use rather than assuming.

```bash
python C:/Users/zerou/AppData/Local/hermes/scripts/worthlesspieceofshitbrowser.py
curl -s http://127.0.0.1:9240/json/list | grep -i mail.yahoo
```

No Yahoo tab? Open one with `PUT http://127.0.0.1:9240/json/new?<urlencoded-url>` and read the returned
`webSocketDebuggerUrl` — a fresh target answers immediately, whereas reusing a target another client holds
makes every `Runtime.evaluate` time out with no reply.

## 1. Search commit

```
https://mail.yahoo.com/n/search/keyword=<urlencoded-query>
```

- The `keyword=` URL commits reliably even when typing into the search box fails (Enter can be swallowed
  or open a composer).
- **A query with a single match redirects straight to `/messages/<id>`** — that is a thread, not a result
  list. Detect it (`/messages/` in the URL) and treat it as one message, not as "N results".
- Do not synthesise keystrokes into the search field.

## 2. Read the rows

```js
[...document.querySelectorAll('div[data-test-id="message-list-item"]')].map(r => r.innerText)
```

- Rows are **`div`**, never `li`.
- The child test-ids that look obvious (`message-subject`, `message-from`, `message-snippet`,
  `message-date`) **do not exist**. Parse the row's `innerText` instead; a sender line looks like
  `Name <addr@example.com> — Subject — snippet — date`.
- Extract the address with a regex from the row text:
  `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}`
- There is no `.zE`-style unread class documented. **Scope the query with `is:unread`** (or Yahoo's
  equivalent label in the UI) rather than trying to read an unread flag off the row, and verify the count
  from the result header.
- `document.body.innerText` includes the sidebar; slice from `Conversations`/`Messages` to `Side Section`.

## 3. Open a message

Click the row's inner `[role="link"]` — clicking the outer container may only *select* it:

```js
document.querySelectorAll('div[data-test-id="message-list-item"]')[0]
        .querySelector('[role="link"]').click();
```

Collapsed messages hide the useful body: click `Show trimmed content` (and `Expand previously seen` for
older thread messages) before concluding a field is absent. Body text reads from
`[data-test-id="message-view-body-content"]`.

## 4. Confirmation gate

Identical policy to Gmail: summarise by sender, wait for the user to name a sender, dry-run, then apply.
Never touch a sender the user did not name.

## 5. Verification checklist — run before trusting mark-read

Because Yahoo's bulk-action surface is unverified here, confirm in this order:

1. `is:unread` search → note the header count (`N of M`).
2. Apply one sender's clear (the script's `mark-read --from X --confirm`).
3. Re-navigate the **same** search URL fresh and re-read the header count.
4. If the count did not drop: try the toolbar control with a real CDP mouse event at its rect centre, and
   if that also fails, fall back to opening each thread (an opened message is marked read by Yahoo's own
   UI) and re-verify.
5. Record what worked in this file, with the date — the next agent should not have to rediscover it.

## 6. Known differences from Gmail

| | Gmail | Yahoo |
|---|---|---|
| row | `tr.zA` | `div[data-test-id="message-list-item"]` |
| unread flag | `classList.contains('zE')` | not documented — scope the query instead |
| search commit | `?q=` **and** `#search/` | `n/search/keyword=` |
| single match | stays a list | may redirect to `/messages/<id>` |
| body | thread pane | `[data-test-id="message-view-body-content"]` |
