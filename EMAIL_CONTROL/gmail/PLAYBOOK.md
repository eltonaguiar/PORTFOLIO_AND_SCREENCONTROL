# Gmail playbook — verified 2026-12-23 on `<ACCOUNT>`

Every claim below was measured in a live session against Gmail's current web UI, driven over CDP on the
agent profile (`C:/Users/zerou/chrome-agent-profile`, port 9240). Where something does **not** work, it is
listed with what was actually observed, because those are the traps that cost the most time.

## 0. Pick the transport

**CDP (preferred).**
```bash
python C:/Users/zerou/AppData/Local/hermes/scripts/worthlesspieceofshitbrowser.py
curl -s http://127.0.0.1:9240/json/version        # must answer
curl -s http://127.0.0.1:9240/json/list           # pick type=="page", url ~ mail.google.com
```
If the launcher says `PAGES: []` or `/json/list` shows only a `service_worker`, the profile's **window** is
gone — re-run the launcher. Do not start a second profile.

**opencode browse.** `browse navigate --browser eltonsmainchrome <url>` then `browse eval --tab <id>
--expression '...'`. `browse tabs --browser <name>` returning `{"tabs":[]}` means that paired browser is
asleep — the navigate will hang past 120 s. Fall back to CDP rather than retrying.

**BrowserOS neo (9010).** `tabs {"action":"new","url":...}` → `opened page N`, then `read` /
`evaluate_in_page`. Remember `evaluate_in_page` runs as a function body: it must `return` a value, and the
result arrives wrapped in `[UNTRUSTED_PAGE_CONTENT]`.

## 1. Navigate — commit the search with the query parameter

```
https://mail.google.com/mail/u/0/?search=all&q=<urlencoded-query>#search/<urlencoded-query>
```

Hash-only navigation frequently leaves the *previous* inbox rendered. Confirm the commit by the title
switching to `Search results - <account> - Gmail`; an uncommitted navigation keeps `Inbox (N) - ...`.

Per-account identity is the `u/<n>` segment — enumerate every account the user mentions.

## 2. Make the list actually readable (the trap that costs an hour)

Gmail's list rows carry `content-visibility: auto`. Off-screen rows exist in the DOM but their `innerText`
is **empty**, so a naive extractor returns 1 row out of 75 and looks like a broken selector.

Measured: 75 `tr.zA` rows present, 1 with text.

Fix, applied before reading:

```js
// once per page, after every navigation
Object.assign(window, {__pf:1});
const s = document.createElement('style');
s.textContent = 'tr.zA, tr.zA * { content-visibility: visible !important; contain: none !important }';
document.head.appendChild(s);
```

Also, when the tab is backgrounded Chrome throttles hydration. Apply, in this order, before reading:

```
Page.setWebLifecycleState   {"state":"active"}
Emulation.setFocusEmulationEnabled  {"enabled":true}
```

then `location.reload()` and wait ~9 s. Without this, searches kept returning exactly one populated row.

## 3. Read the rows

```js
[...document.querySelectorAll('tr.zA')].map(r => {
  const t = s => { const e = r.querySelector(s); return e ? e.innerText.trim() : ''; };
  return {
    unread: r.classList.contains('zE'),
    from:   t('.yW span[email]') || t('.yW') || t('.zF'),
    email:  (r.querySelector('.yW span[email]') || {}).getAttribute?.('email') || '',
    subj:   t('.y6') || t('.bog'),
    snip:   t('.y2'),
    date:   t('.xW span') || t('.xW')
  };
})
```

- `tr.zA` = message row in inbox, category and search views (identical markup).
- `.zE` = **the only** reliable unread flag. Bold text is CSS; there is no "unread" class beyond this.
- Sidebar counts are unparsable from `innerText` — label names and numbers arrive on separate lines, so
  pairing them ("Drafts 408", "Spam 408") is guesswork. Trust `Inbox (N)` in the title and per-search
  `N–M of K` markers instead.

## 4. Scope by sender, and scope by tab

- One sender: `is:unread from:ladders.com`
- One category: `is:unread category:primary in:inbox`
- Everything unread in the inbox, across tabs, is **much** larger than the Primary tab number:
  measured 257 vs 75. If the user says "the inbox", say which scope you counted.

## 5. Mark read — what works and what silently does nothing

**Works: opening the thread.** Dispatching a real click on the subject marks the thread read.

```js
const s = document.querySelectorAll('tr.zA')[0].querySelector('.y6');
s.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, view:window}));
// wait ~3 s, then history.back(), wait ~3 s, repeat for the next row
```

Verified: a 47-message query fell to 36 after a batch of opens, and a follow-up `is:unread from:ladders.com`
returned `No matches`.

**Works: selecting rows.** A JS `.click()` on the **cell**, not the checkbox, sets `aria-checked`:

```js
document.querySelectorAll('tr.zA td.oZ-x3').forEach(td => td.click());   // -> 47 checked
```

**Does NOT work: the toolbar "Mark as read" button.** It is
`div[role=button][aria-label="Mark as read"]`. Tested four ways — `element.click()`, a real
`Input.dispatchMouseEvent` press/release at its rect centre (306,51), after selecting all 47, and again after
a reload. Selection stayed at 47 and the unread count did not move. Treat it as inert in automation.

**Does NOT work: the header select-all.** `span.T-Jo.J-J5-JI.T-Jo-ayH` reports `aria-checked="mixed"` and
clicking it (JS or real mouse at 98,144) does not select the page. Select rows individually via `td.oZ-x3`.

## 6. Verify before reporting success

Re-navigate the search URL (a fresh load, not the current view) and read the pane summary:

- `No matches` / `No messages matched your search` → the sender is clear.
- `1–N of M` → still M unread; report the number, don't claim success.

A stale view happily re-renders the old rows and old count — observed reporting `1–46 of 46` for a query
that had actually dropped to zero. The reload is not optional.

## 7. Confirmation gate (policy)

1. `senders` → present the grouped list (sender, count, example subjects).
2. User names a sender (or a set).
3. `mark-read --from <sender>` **without** `--confirm` prints exactly what would change — show it.
4. Only on an explicit yes: re-run with `--confirm`.
5. Re-run `senders` and quote the new counts.

Never mark mail read that the user did not name. Never touch a sender that looks like the user's own future
employer, an onboarding thread, or a security alert, even if it arrives in bulk.
