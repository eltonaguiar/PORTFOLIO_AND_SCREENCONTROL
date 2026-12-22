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
