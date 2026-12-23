# Yahoo Mail DOM reference

Status: carried from a previously verified session (see `../gmail/../PROMPTS.md` and the
`worthlesspieceofshitbrowser` skill reference). Re-verify before adding entries as ✔.

## Message list

| purpose | selector | notes |
|---|---|---|
| message row | `div[data-test-id="message-list-item"]` | rows are **divs, never `li`** |
| clickable link inside a row | `[role="link"]` | click this, not the outer container (which may only select) |
| subject / from / snippet / date children | `message-subject`, `message-from`, `message-snippet`, `message-date` | ✘ **these test-ids do not exist**; parse `row.innerText` |
| sender address | regex over row text | `[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}` |
| message body | `[data-test-id="message-view-body-content"]` | expand `Show trimmed content` first |
| unread flag | not documented | scope the query with `is:unread` instead of reading a class |

## Search

```
https://mail.yahoo.com/n/search/keyword=<urlencoded-query>
```

- Commits reliably from the URL; typing into the box + Enter can be swallowed or open a composer.
- **One match redirects to `/messages/<id>`** — that is a thread, not a result list.
- `from:toronto.ca` also matches display names and automated senders; verify the address in the opened message.

## Text hygiene

`document.body.innerText` includes the sidebar and collapsed summaries. Slice from `Conversations` /
`Messages` to `Side Section` when summarising.

## Known gaps (do not paper over)

- No documented unread class → always scope by query and quote the header count.
- Bulk "mark as read" control: unverified. The script uses open-thread-and-return and then re-reads.
- Yahoo's result-count marker is less reliable than Gmail's `N–M of K`; say "check manually" rather than
  declaring success on an ambiguous read.

## Never

Same rules as Gmail: no cookie export, no credential entry, no unconfirmed bulk changes.
