# Webchat → API / browser-chat access research — 2026-12-22 18:20 UTC

**Author:** buffy (freebuff) on gx10-c9b9
**Scope:** which free/open-source "website → API / chat" protocols can actually hold a
chat with browser-only AI sites, tested live on the five requested targets.

**Targets tested**

1. https://chat.deepseek.com/
2. https://chat.qwen.ai/
3. https://mimo.mi.com/studio/#/chat
4. https://chat.inceptionlabs.ai/
5. https://duck.ai/

## Result in one line

**Driving the real browser through `opencode browse` (BROWSEOS NEO BLUE, the Windows
browser attached to the relay at `127.0.0.1:19988`) was the only method tested that
worked on all five sites.** Plain HTTP replay and `api-anything` failed on duck.ai.
Read-only scrapers (crawl4ai, firecrawl-local) cannot hold a chat session.

## What was tested live (2026-12-22, ~18:06–18:18 UTC)

All browser tests used the same flow: `browse navigate <url>` →
`browse snapshot --tab <id>` → `browse fill <ref> "Reply with exactly: PING-<SITE>"`
→ `browse press Enter` (or `browse click "Send message"`) → poll `browse eval
"document.body.innerText"` until the answer appears. All sites were already logged in
in the real Windows browser (Elton Aguiar profile); no login or cookie extraction was needed.

| Site | Browser chat | Answer seen | Model shown | Approx. wait |
|---|---|---|---|---|
| duck.ai | **WORKS** | `PING-DUCK` | GPT-6 Luna | < 8 s |
| chat.inceptionlabs.ai | **WORKS** | `PING-INCEPTION` | Mercury 3 | < 15 s |
| chat.deepseek.com | **WORKS** | `PING-DEEPSEEK` (with short "Thought for 1 second") | DeepSeek (thinking mode) | ~19 s |
| chat.qwen.ai | **WORKS** | `PING-QWEN` ("Thinking completed") | Qwen3.7-Plus | ~26 s |
| mimo.mi.com/studio/#/chat | **WORKS** | `PING-MIMO` | MiMo-V2.6-Pro | ~32 s |

Notes:
- DeepSeek: the input is `textbox "Message DeepSeek"`; Enter submits.
- Qwen: `textbox "Ask Qwen"`; Enter submits.
- MiMo: `textbox "Ask me anything! Hold Shift+Enter to start a new line."`; the send
  button starts disabled and becomes enabled after the fill. First attempt created a
  new conversation shown in the sidebar as `PING-MIMO Response`.
- Inception: `textbox "How can I help you?"`; click `Send message`.
- duck.ai: `textbox "Ask anything privately"`; Enter submits. The page already had
  many earlier chats, so the real browser profile is in use.

### Network capture on duck.ai and DeepSeek (via `browse network`)

`browse network <tab> start --json '{"bodies":true}'` captured the real calls:

- duck.ai: `GET https://duck.ai/duckchat/v1/status`, then
  `POST https://duck.ai/duckchat/v1/chat` (SSE answer), with `x-vqd-hash-1` and
  `x-fe-version` headers; cookies/authorization are redacted by browse.
- DeepSeek: `POST https://chat.deepseek.com/api/v.../chat_session/create` then
  `POST https://chat.deepseek.com/api/v.../chat/completion` with JSON body
  `{chat_session_id, parent_message_id, model_type, prompt,
  thinking_enabled, search_enabled, ...}`; response is SSE.

This proves the endpoints are easy to capture. It does **not** make them replayable
without the session cookies and the site's anti-bot tokens.

## Other protocols — tested or assessed

| Protocol / repo | Status | Fit for chatting | Evidence |
|---|---|---|---|
| **opencode browse / browseros-neo MCP** (drive the real browser) | **TESTED — works on all 5** | **Best tested method.** Keeps the user's logins, passes JS challenges, reads the streamed answer from the DOM. | 5/5 `PING-*` answers above. |
| **Direct HTTP replay** (curl/python with captured endpoint) | **TESTED — fails** | duck.ai returned **HTTP 418 `ERR_CHALLENGE`** on `POST /duckchat/v1/chat` even with the fresh `x-vqd-hash-1` challenge header from `/duckchat/v1/status`. The challenge needs the page's JS. | Test at 18:18 UTC: status 200, challenge len 5436, chat POST → 418. |
| **api-anything** (`goodnight000/api-anything`, v0.4.0; wrapper `tools/consult_webchat.py`) | **TESTED — fails for chat** | `learn --site duckai --write` returned `ok:true` but learned **`GET https://duck.ai/` (HTML shell)**, not the chat POST. `ask --site duckai --allow-writes` then returned the page HTML, not an answer. | Run at 18:19 UTC in findtorontoevents_antigravity.ca. |
| **reverse-api-engineer** (kalil0321) | NOT TESTED | HAR capture + LLM codegen into a typed client. Useful to generate a client, but needs a logged-in browser session for its own Playwright profile, and chat needs POST + tokens. More setup than driving browse; the capture part is already done by `browse network`. | README/docs (GitHub, reverseapi.dev). |
| **browse2api** (Aditya8840) | NOT TESTED | Browser-extension recording of user flows → reusable HTTP endpoints; same idea as reverse-api-engineer. Plausible for logged-in sites, but needs its own extension. | Repo description. |
| **web2api** (Endogen) | NOT TESTED | Playwright + YAML recipes (optional Python for interactive sites) → REST API. Can drive a browser but still is browser automation, with recipe files to maintain. | GitHub README. |
| **crawl4ai** (unclecode) | NOT TESTED | Playwright page → Markdown/JSON scraper. Read-only; no chat/login flow. Cannot send prompts to a chat UI by itself. | Docs. |
| **firecrawl-local** (firecrawl/firecrawl) | NOT TESTED | Local Rust binary: scrape/map/crawl/batch to Markdown. Interact endpoint is cloud-only; local routes are read-only. Not for chatting. | `apps/local` README. |
| **browseros-neo MCP** on Windows `:9010` | NOT TESTED directly | Same browser family; `browse` CLI was already connected to **BROWSEOS NEO BLUE**, so the MCP tunnel was not needed. (Note: `:9010` is loopback-only on Windows; it needs an SSH tunnel `ssh -N -L 9010:127.0.0.1:9010 win081g9oh`.) | Tunnel check: no listener on gx10 `:9010`. |

## Why direct API/cookie replay is harder here

- `browse execute` explicitly refuses `context.cookies()`: "cookies stay in the user's
  browser; read what the page can see with `page.evaluate(() => document.cookie)`".
  HttpOnly session cookies are therefore not extractable through browse.
- duck.ai's `x-vqd-hash-1` is a JS challenge blob; a fresh header without solving it
  gives HTTP 418 `ERR_CHALLENGE`.
- DeepSeek's completion call needs both the session cookie and the session id from
  `chat_session/create`; replay would need both plus a cookie export from the Windows
  Chrome profile (e.g. via the neo MCP `credentials` tool or Chrome DevTools).

## Recommendation / next steps

1. **Use `browse` (opencode browse) against BROWSEOS NEO BLUE for browser-only chat.**
   It is the most efficient tested method: one CLI, existing logins, all five sites
   work, 8–32 s per answer.
2. Keep prompts short and parse the answer with a site-specific wait (e.g. wait until
   the reply contains a token other than the prompt). Note that the naive
   `innerText.includes("PING-X")` check also matches the echoed user prompt — wait for
   the assistant region / a completion marker instead.
3. If true headless replay is needed later: use the neo MCP `credentials` tool (or the
   Windows Chrome profile) to export cookies, then either (a) `reverse-api-engineer`
   with a captured HAR from `browse network`, or (b) a small Python client for the
   DeepSeek/Qwen/MiMo endpoints. For duck.ai the `x-vqd-hash-1` challenge must be
   solved with a browser (e.g. Playwright `page.evaluate`).
4. Do not rely on `api-anything` for these chat sites: it learns the HTML shell GET,
   not the answer POST. Read-only scrapers (crawl4ai, firecrawl-local) are not for chat.

## Reproduce

```bash
# browser path (works today)
browse navigate "https://duck.ai/" --json '{}'
browse snapshot --tab <id>
browse fill <ref> "Reply with exactly: PING-DUCK" --tab <id>
browse press Enter --tab <id>
browse eval "document.body.innerText" --tab <id>

# capture the real calls
browse network <tab> start --json '{"bodies":true}'
browse network <tab> stop > duck_net.json
```

---

## Addendum (2026-12-22 18:40 UTC): methodology double-check, external critique, cookie blocker tests

### 1. Latency numbers were inflated — corrected figures

The first pass measured with fixed sleeps and polled `document.body.innerText` for the
`PING-*` token. **That token also matches the echoed user prompt**, so the first timing
was not an answer-time measurement. A stricter test used a unique nonce and waited
until the nonce appeared **twice** in `innerText` (prompt + assistant answer), polling
every 0.5 s from the Enter/Send keypress:

| Site | Stricter answer time | Note |
|---|---|---|
| duck.ai | **0.8 s** | GPT-6 Luna |
| chat.deepseek.com | **1.8 s** | short "Thought for 1 second" reply |
| chat.inceptionlabs.ai | **2.0 s** | Mercury 3 |
| chat.qwen.ai | **4.6 s** | "Thinking completed" |
| mimo.mi.com/studio/#/chat | **7.5 s** | MiMo-V2.6-Pro |

Takeaway: browser automation is faster than first reported. The earlier 8–32 s figures
were measurement artifacts. Longer answers stream for longer, so these are times to a
short exact reply.

### 2. External AI critique (asked all five sites through the same browser path)

- **DeepSeek** — missed risks: CDP traces, fixed timing, rate limits, account bans;
  `cf_clearance` cookies are bound to IP + User-Agent; some sites keep session state in
  `localStorage`, so cookies-only replay fails. Tool to try: **Nanobrowser** or
  **Playwright `storageState`**. Browser automation is better when JS challenges exist;
  the best pattern is **hybrid**: use the browser to log in / clear the challenge, then
  replay authenticated XHR/fetch over HTTP with a stable IP/UA fingerprint.
- **Qwen** — risks: account suspension, ToS, anti-bot systems (Turnstile/Datadome).
  Tool to try: **Camoufox** or Playwright + stealth plugin. Browser automation is better
  because of dynamic nonces, encrypted payloads, active JS handshakes. Latency tip:
  headless with pre-warmed sessions, block media/CSS, inject values via DOM instead of
  visual typing/clicking.
- **MiMo** — risks: account bans / anti-circumvention, silent fragility (rotated tokens,
  `sec-ch-*`, TLS/JA3, timing). Tool to try: **Playwright `launchPersistentContext`**
  (real profile, logged-in) + **`page.evaluate(fetch(...))`** (in-page fetch rides the
  browser's cookies/fingerprint/challenge clearance); **mitmproxy** to diff replay;
  **nodriver** as next step. Verdict: in-page fetch beats pure replay and pure UI
  automation, but still needs the real browser context.
- **Inception (Mercury 3)** — per-site checks differ (Turnstile vs Origin/Referer on
  SSE upgrades vs token rotation), so one method will not port cleanly. Browser
  automation wins; best hybrid is a real headed browser to pass the challenge once,
  then in-page `fetch()` loops for speed and SSE streaming.
- **duck.ai (GPT-6 Luna)** — risks: exposing session cookies/prompts/account data and
  violating site terms / anti-abuse controls. Use test accounts and do not log/export
  secrets. Try Playwright. Browser automation is less brittle. Treat the HTTP 418
  challenge as a boundary — use a documented API or get permission.

### 3. Cookie-export blocker — what was tested

- **`browse execute`** refuses `context.cookies()`:
  `"context.cookies() is not supported in browse's execute; cookies stay in the user's browser"`.
- **browseros-neo MCP on Windows `:9010`** (reached with
  `ssh -N -L 9010:127.0.0.1:9010 win081g9oh`): MCP handshake 200, `tools/list` shows
  24 tools, and `tabs list` works on the same browser profile. But its `credentials`
  tool only lists/adds/fills **passwords**, not cookies. No cookie export.
- **Windows Chrome debug port:** no listener on 9222/9223/9224/9229 (71 `chrome.exe`
  processes; only 9010 and 19988 are listening on the checked ports). A direct CDP
  cookie dump is not available without starting Chrome with a debug port or decrypting
  the Windows Chrome cookie DB (DPAPI).
- **Verdict:** the cookie-export blocker is real. Clearing it needs either a helper
  extension / Chrome with `--remote-debugging-port`, or the hybrid approach the web
  AIs recommend: keep a real browser context and use in-page `fetch()` for speed.

### 4. `api-anything` note

`api-anything` 0.4.0 learned `GET https://duck.ai/?q={prompt}` (the HTML shell), and
`ask --allow-writes` returned page HTML, not an answer. The newer fork
`mtbun/api-anything` records browser sessions into an OpenAPI spec — not tested here.
