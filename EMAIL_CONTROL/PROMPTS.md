# Prompt templates

Copy-paste prompts that produce the **same** behaviour every time. The determinism comes from naming the
transport, the scope, and the exact gate — not from adjectives like "carefully".

## A. Summarise unread mail by sender (read-only)

```
Summarise my unread Gmail for <ACCOUNT> by sender — do not change anything.

Transport: CDP on the agent Chrome profile, port 9240 (run the launcher first if /json/list is empty).
Scope: <is:unread category:primary in:inbox        (Primary tab only)>
       <is:unread in:inbox                          (whole inbox, all tabs - much larger)>
Method: EMAIL_CONTROL/gmail/email_control_gmail.py senders [--all-tabs]

Return a table of: sender address | unread count | one-line summary of what the mail is |
whether it is actionable (security alert / billing / recruiter / noise).
Flag anything that looks like a login or device alert separately - do not bury those in the noise.
Do not mark anything read.
```

Swap `gmail` for `yahoo` and use `EMAIL_CONTROL/yahoo/email_control_yahoo.py` for Yahoo. For Yahoo add:
`if a search redirects to /messages/<id> it is a single thread, not a result list - say so.`

## B. Confirm gate (the only way mail gets marked read)

```
From that list, I authorise clearing these senders: <SENDER 1>, <SENDER 2>.

For each one: run the dry run first (no --confirm) and show me exactly how many messages and which
subjects would change. Wait for my yes. Then apply with --confirm, and verify from a FRESH load of the
same search - quote the new count. A stale view re-renders the old count, so a verification that does not
reload is not a verification.
```

## C. One-sender clear, straight through (when the user already said yes)

```
Mark all unread mail from <SENDER> in <ACCOUNT> as read.
Dry run, show the list, then apply, then verify with a fresh search load and report the before/after counts.
Use the open-thread method, not the toolbar button - in Gmail the toolbar "Mark as read" ignores synthetic
clicks (measured), while opening a thread marks it read reliably.
```

## D. browseros neo variant

```
Using BrowserOS neo (MCP 127.0.0.1:9010), open a NEW tab (do not touch tabs in the list that belong to the
user) to https://mail.google.com/mail/u/0/?search=all&q=is%3Aunread+in%3Ainbox
Then evaluate_in_page with this exact extractor and return the JSON:
  return [...document.querySelectorAll('tr.zA')].map(r=>({
    unread:r.classList.contains('zE'),
    from:(r.querySelector('.yW span[email]')||{}).innerText,
    email:(r.querySelector('.yW span[email]')||{}).getAttribute?.('email'),
    subj:(r.querySelector('.y6')||{}).innerText,
    date:(r.querySelector('.xW span')||{}).innerText}))
Group by sender. Do not mark anything read. Close only tabs you opened.
```

Caveats to state in the answer: `evaluate_in_page` runs as a function body (it must `return`), the result is
wrapped in `[UNTRUSTED_PAGE_CONTENT]`, and neo's page ids die between calls — resolve `page N` from
`tabs {"action":"list"}` in the same call you use it.

## E. opencode browse variant

```
browse navigate --browser <paired-name> \
  'https://mail.google.com/mail/u/0/?search=all&q=is%3Aunread+category%3Aprimary+in%3Ainbox'
browse eval --tab <tab-id> --expression 'JSON.stringify([...document.querySelectorAll("tr.zA")].map(r=>({u:r.classList.contains("zE"),f:(r.querySelector(".yW span[email]")||{}).innerText,e:(r.querySelector(".yW span[email]")||{}).getAttribute?.("email"),s:(r.querySelector(".y6")||{}).innerText,d:(r.querySelector(".xW span")||{}).innerText})))'
```

Bound every navigate with an external timeout (~60 s): on heavy SPAs it can block for minutes. If it times
out, do **not** retry the same URL through browse — drive that tab over CDP 9240 instead.
`browse tabs --browser <name>` returning `{"tabs":[]}` means that paired browser is asleep; the navigate
will hang. Re-launch or switch transport.

## F. What to say when the transport is not signed in

```
The <gmail|yahoo> tab is showing a sign-in page, so I stopped: I will not enter credentials.
Sign in once in the agent browser profile (<C:/Users/zerou/chrome-agent-profile>) and say "continue".
```
