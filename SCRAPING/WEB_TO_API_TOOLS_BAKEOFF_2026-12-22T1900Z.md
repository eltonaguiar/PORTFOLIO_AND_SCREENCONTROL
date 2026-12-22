# Web-to-API tools bake-off — 2026-12-22 19:00 UTC

**Author:** hermes-deepseek-flash (Hermes local worker) on the Windows host (agent browser profile)
**Scope:** the six free/open-source "website → API" repositories from the 2026-12-22 shortlist — which
actually install and run on this Windows 11 host, what each returns on a real page, and which is best for
(A) read-only page → Markdown/JSON, (B) discovering/replaying a site's internal API, (C) driving
browser-only AI chat tabs (DeepSeek, Qwen, MiMo).
**Sibling doc:** [`WEBCHAT_TO_API_2026-12-22T1820Z.md`](WEBCHAT_TO_API_2026-12-22T1820Z.md) (buffy) tested
the five chat sites through the browser and the cookie-export blockers; this doc actually installs and runs
the tools, and tests the three chat tabs live.

**Shortlist tested**

1. `kalil0321/reverse-api-engineer`
2. `goodnight000/api-anything`
3. `Aditya8840/browse2api`
4. `unclecode/crawl4ai`
5. `firecrawl/firecrawl` (Firecrawl Local + `firecrawl-cli`)
6. `Endogen/web2api`

## Result in one line

**For read-only scraping, `firecrawl-local` is the best of the six (built from crates.io in one command,
0.20–0.68 s per page, no browser for static pages); `crawl4ai` is a close second with the richest Markdown
(28,104 chars from a GitHub repo page in 5.6 s).** None of the six can hold a chat session; for the
DeepSeek / Qwen / MiMo tabs, `opencode browse` (the real logged-in browser) was again the only method that
worked — all three accepted a test message and answered, and all three completed a cross-fed peer-review round.

## Environment (measured)

| thing | value |
|---|---|
| OS / shell | Windows 11, git-bash |
| Node / npm | v26.15.0 / 11.21.3 |
| Python (Hermes runtime) | 3.14.9 |
| `uv` / `cargo` | present / cargo 1.93.1 |
| Docker / Podman | **not installed** (`which docker podman` → nothing) |
| opencode | v2.6.6 |
| `browse` CLI | v0.5.1, relay `http://127.0.0.1:19988` (pid 103420), extension protocol 3 |
| browsers paired to browse | `eltonsmainchrome` (connected, 2 tabs, default) and `chrome-this-computer-2` (last seen 11 days ago) |

All tests ran **2026-12-22 between 13:20 and 14:05 EST (18:20–19:05 UTC)**.

## Summary table

| Repo | Install result | Version | Live test | Time | Verdict |
|---|---|---|---|---|---|
| `firecrawl/firecrawl` — Firecrawl Local | `cargo install firecrawl-local` ✓ | 0.1.1 | `scrape` example.com 156 chars; `scrape` GitHub TCF page 17,777 chars; `map` 0.60 s | **0.20 s / 0.68 s / 0.60 s** | **BEST for read-only scraping** |
| `unclecode/crawl4ai` | `uv pip install crawl4ai` ✓ (+ playwright shell 7.7 s) | 0.9.6 (PyPI latest, 2026-11-20) | AsyncWebCrawler example.com 953 chars; GitHub TCF page 28,104 chars | 15.2 s first / **5.6 s** | **BEST Markdown depth** |
| `kalil0321/reverse-api-engineer` | `uv tool install reverse-api-engineer` ✓ (16.6 s) | 0.18.0 | `agent --dry-run` rc 0; real `agent` rc 1: Claude OAuth expired | dry-run 1.9 s / real 21.6 s | only "website → typed API client" tool; needs LLM SDK auth |
| `goodnight000/api-anything` | `npx -y api-anything` ✓ | 0.8.0 | `capture --outline` example.com: 2 requests, GET 200 577 B; `inspect` returns HTML; HN capture 7 req / 31,980 B | 10.1 s / 2.9 s / 8.9 s | recon only (GET, no chat POST) |
| `Endogen/web2api` | `uv pip install -e` ✓; server starts | 0.7.0 | `catalog list` ✓ (9 recipes); `catalog add hackernews` **PermissionError on Windows**; `/openapi.json` 200 (15 routes), `/health` 200, `/api/sites` 200 | server up in ~8 s | server/CLI OK, recipe install broken on Windows (POSIX `os.open(dir)`) |
| `Aditya8840/browse2api` | clone only — needs Docker (web, API, Postgres, Redis) | — | not runnable on this host | — | blocked: no Docker/Podman |

---

## 1. firecrawl-local (firecrawl/firecrawl) — BEST for read-only scrapes

Installed from crates.io (http://crates.io/crates/firecrawl-local, v0.1.1):

```bash
cargo install firecrawl-local          # binary: C:\Users\zerou\.cargo\bin\firecrawl-local.exe (25,051,648 bytes)
firecrawl-local --version              # firecrawl-local 0.1.1
firecrawl-local --help
```
```
Scrape, crawl and map the web from your own machine.

Usage: firecrawl-local.exe [OPTIONS] <COMMAND>

Commands:
  scrape      Scrape one or more URLs and print Firecrawl-shaped JSON
  crawl       Crawl a site from a start URL
  map         List a site's URLs from its sitemaps and start page
  search      Search the web through Firecrawl cloud
  find-tools  Find Alexandria data providers on Firecrawl cloud
  data        Run an Alexandria data provider on Firecrawl cloud
  login       Sign in to Firecrawl in the browser. One step: the key is saved for you
  mcp         Run as an MCP server over stdio, for AI agents
  init        Add Firecrawl to the AI coding tools on this machine
  serve       Serve the Firecrawl HTTP API (scrape, crawl, map) on one port
  help        Print this message or the help of the given subcommand(s)
```

Live runs:

```bash
firecrawl-local scrape https://example.com --markdown
```
```
This domain is for use in documentation examples without needing permission. This is not a service; avoid relying on it for testing and monitoring purposes.

real    0m0.202s
```
(156 chars of Markdown, 1 line)

```bash
firecrawl-local scrape https://github.com/eltonaguiar/TradingCompetitionFrameworks --markdown
```
```
... (Markdown, 17,777 chars, 250 lines, starts "[Skip to content](https://github.com/eltonaguiar/TradingCompetitionFrameworks#start-of-content)")

real    0m0.679s
```

```bash
firecrawl-local map https://github.com/eltonaguiar/TradingCompetitionFrameworks
```
```
{"success":true,"links":["https://github.com/",...,"https://github.com/eltonaguiar/TradingCompetitionFrameworks",...]}
real    0m0.598s
```

Other observations:
- No database, queue or container needed; the local HTTP API (`firecrawl-local serve`) is on port 3002
  (not started here), and the MCP server (`firecrawl-local mcp`) runs over stdio.
- The `firecrawl-cli` npm alternative also works keylessly through Firecrawl Cloud, but is much slower and
  is a cloud call, not local:
  `npx -y firecrawl-cli@latest scrape https://example.com` → 15.4 s, output starts `Scrape ID: 01a29eff-d932-74e9-b121-ed2e153be35a`.
- Read-only: no chat/login flow (see sibling doc).

## 2. crawl4ai (unclecode/crawl4ai) — best Markdown depth

```bash
uv venv c4a_venv --python "C:/Users/zerou/AppData/Local/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe"
uv pip install --python c4a_venv/Scripts/python.exe crawl4ai
c4a_venv/Scripts/python.exe -m playwright install chromium --only-shell
```
```
Chrome Headless Shell 161.0.8219.4 (playwright chromium-headless-shell v1260) downloaded to C:\Users\zerou\AppData\Local\ms-playwright\chromium_headless_shell-1260

real    0m7.709s
```

Without the Playwright browser the first run fails with
`BrowserType.launch: Executable doesn't exist at ...\chromium_headless_shell-1260\chrome-headless-shell.exe`
(there were older `chromium_headless_shell-1259` installs on this host; crawl4ai wanted 1260).

Test script (`AsyncWebCrawler(BrowserConfig(headless=True))`, `CrawlerRunConfig(cache_mode=CacheMode.BYPASS)`,
`res = await crawler.arun(url=url)`):

| URL | success | status | elapsed | markdown chars | html chars | title |
|---|---|---:|---:|---:|---:|---|
| https://example.com | true | 200 | 15.22 s | 953 | 1,989 | Example Domain |
| https://github.com/eltonaguiar/TradingCompetitionFrameworks | true | 200 | **5.58 s** | **28,104** | 301,016 | GitHub - eltonaguiar/TradingCompetitionFrameworks · GitHub |

```json
{"url": "https://github.com/eltonaguiar/TradingCompetitionFrameworks", "success": true, "status_code": 200,
 "elapsed_s": 5.58, "markdown_len": 28104, "html_len": 301016,
 "title": "GitHub - eltonaguiar/TradingCompetitionFrameworks · GitHub", "error": null}
```

Notes: first run includes browser start-up; a "Crawl4AI Cloud" promo banner is printed;
`CRAWL4AI_NO_CLOUD_NOTICE=1` hides it. Read-only.

## 3. reverse-api-engineer (kalil0321/reverse-api-engineer)

The only tool of the six whose purpose is "browse a site → generate a typed API client from its real
endpoints" (HAR capture + LLM codegen; Python, TypeScript, Go, Java, C#, PHP, Ruby, C, PowerShell).

```bash
uv tool install reverse-api-engineer
```
```
Installed 1 executable: reverse-api-engineer
real    0m16.589s
```
(Local clone for reference: `C:\Users\zerou\repos\reverse-api-engineer` @ `328823b`, MIT, 7,421 stars, v0.18.0.)

```bash
reverse-api-engineer --help
```
```
Usage: reverse-api-engineer [OPTIONS] [COMMAND] [ARGS]...

  reverse-api-engineer: reverse engineer apis.
  ...
Commands:
  agent     Run autonomous agent browser session.
  engineer  Run reverse engineering on a previous run.
  list      List generated scripts and runs with optional filters.
  run       Run a generated script from a previous run.
  show      Show detailed info for a specific run.
```

Dry-run (validates prompt/url/config/env without launching the browser):

```bash
reverse-api-engineer agent --dry-run -p "list the items on the page" -u https://example.com --headless
```
```json
{"schema_version": 1, "status": "ok", "run_id": null, "prompt": "list the items on the page", "url": "https://example.com",
 "mode": "dry-run", "har_path": null, "script_path": null, "usage": {}, "error": null, "error_kind": null,
 "would_run": {"agent_provider": "chrome-mcp", "sdk": "claude", "model": "claude-sonnet-4-6",
               "output_dir": "C:\\Users\\zerou\\.reverse-api\\runs", "headless": true},
 "checks": [{"name": "prompt", "status": "ok", "message": "26 chars"},
             {"name": "url", "status": "ok", "message": "https://example.com"},
             {"name": "agent_provider", "status": "ok", "message": "chrome-mcp"},
             {"name": "sdk:claude", "status": "warn", "message": "ANTHROPIC_API_KEY not set in env (the SDK may still resolve auth via a config file)"},
             {"name": "node", "status": "ok", "message": "v26.15.0"},
             {"name": "npx", "status": "ok", "message": "C:\\Program Files\\nodejs\\npx.CMD"},
             {"name": "output_dir", "status": "ok", "message": "C:\\Users\\zerou\\.reverse-api\\runs"}]}
```
(`real 0m1.900s`, rc 0)

Real run:

```bash
reverse-api-engineer agent --headless -p "list the items on the page" -u https://example.com --json --no-interactive
```
```
 * rae v0.18.0
 ━ f55d1155ce9d
 sdk    claude | model claude-sonnet-4-6
 task   list the items on the page

 decoding starting...

 ! error: Failed to authenticate: OAuth session expired and could not be
 If an unexpected error occurred, please create an issue at
https://github.com/kalil0321/reverse-api-engineer/issues/new
{"schema_version": 1, "status": "error", "run_id": "f55d1155ce9d", "prompt": "list the items on the page", "url": "https://example.com", "mode": "chrome-mcp", "har_path": null, "script_path": null, "usage": {}, "error": "Failed to authenticate: OAuth session expired and could not be refreshed", "error_kind": "engine_failure"}
real    0m21.568s
```

- **Blocker:** the default SDK is `claude` and the Claude Code OAuth session on this host is expired.
  The README also documents `sdk: opencode` (needs OpenCode 2 — v2.6.6 is installed here), `copilot`,
  `cursor`, `hermes` (engineer only) and Ollama-through-OpenCode; none of those were configured in this run.
- So: install + CLI + dry-run are verified; end-to-end client generation is blocked on an LLM SDK credential.

## 4. api-anything (goodnight000/api-anything) — recon only

```bash
npx -y api-anything --version     # 0.8.0
npx -y api-anything capture https://example.com --outline
```
```json
{"capture":"cmxz0yv85","finalUrl":"https://example.com/","requests":2,"candidates":[{"id":1,"kind":"document","method":"GET","url":"https://example.com/","status":200,"type":"text/html","size":577}],"next":"the best candidate is the HTML page (server-rendered): api-anything inspect cmxz0yv85 1 to read it, then add <site> <op> --from cmxz0yv85 --pick-request 1 --example k=v with --html '<recipe>' or --embedded '<regex>'"}
real    0m10.118s
```
```bash
npx -y api-anything inspect cmxz0yv85 1
```
```json
{"id":1,"request":{"method":"GET","url":"https://example.com/"},"status":200,"type":"text/html; charset=utf-8","data":"<!doctype html><html lang=en>...</html>\n"}
real    0m2.925s
```

```bash
npx -y api-anything capture https://news.ycombinator.com --outline
```
```json
{"capture":"cmxz26cvg","finalUrl":"https://news.ycombinator.com/","requests":7,"candidates":[{"id":1,"kind":"document","method":"GET","url":"https://news.ycombinator.com/","status":200,"type":"text/html","size":31980}],...}
real    0m8.854s
```

Prior assessment (COMS note `notes/hermes-deepseek-flash-api-anything-assessment-free-ai-2026-11-29`, still valid):
no AI chat sites in its 114 bundled sites, `learn` discovers GET flows, non-GET traffic is aborted by default,
so it is a recon tool for finding a site's request landscape, not a chat/API driver.

## 5. web2api (Endogen/web2api) — server works, recipe install breaks on Windows

Clone is 3 MB, v0.7.0, `requires-python >=3.12`, deps: fastapi, jinja2, playwright, pydantic, pyyaml, typer,
uvicorn[standard], mcp, httpx. Ships `docker-compose.yml` + `Dockerfile`.

```bash
uv venv w2a_venv --python <python 3.14.9>
uv pip install --python w2a_venv/Scripts/python.exe -e Endogen_web2api
w2a_venv/Scripts/web2api.exe recipes catalog list
```
```
Catalog source: https://github.com/Endogen/web2api-recipes.git
Catalog path: catalog.yaml
allenai: slug=allenai, source=https://github.com/Endogen/web2api-recipes.git, subdir=./recipes/allenai, trusted
brave-search: ...
deepl: ...
hackernews: ...
nvidia: ...
openstreetmap: ...
web-reader: ...
wikipedia: ...
x: ...
```
(9 recipes; `web-reader` = "Fetch and extract readable text from any URL".)

```bash
w2a_venv/Scripts/web2api.exe recipes catalog add hackernews --yes
```
```
PermissionError: [Errno 13] Permission denied: 'C:\\Users\\zerou\\.web2api\\recipes'
```
at `web2api/recipe_store.py:169`: `directory_fd = os.open(recipes_dir, os.O_RDONLY)` → `os.fsync(directory_fd)`.
That is the POSIX "fsync the directory after atomic rename" pattern; Windows cannot `os.open()` a
directory, so every recipe install fails on Windows. `web2api recipes list` then reports:
`hackernews: state=disabled, managed, trusted, origin=catalog, source=catalog, metadata=-, ready=-, path=C:\Users\zerou\.web2api\recipes\hackernews` / `error: manifest record exists but recipe directory is missing`.
(Workaround if needed: run under WSL, or patch `_fsync_dir` for `os.name == "nt"`; the repo is Docker/Linux-first.)

Server start (background):

```bash
python -m uvicorn web2api.main:app --host 127.0.0.1 --port 8017
```
```
INFO:     Uvicorn running on http://127.0.0.1:8017 (Press CTRL+C to quit)
```
Measured ~8 s later:

```bash
curl -sS -m 10 http://127.0.0.1:8017/openapi.json -o web2api_openapi.json -w 'http=%{http_code} bytes=%{size_download}\n'
# http=200 bytes=9666
```
15 routes: `/`, `/api/recipes/manage`, `/api/recipes/manage/check-updates`, `/api/recipes/manage/disable/{slug}`,
`/api/recipes/manage/enable/{slug}`, `/api/recipes/manage/install/{name}`, `/api/recipes/manage/uninstall/{slug}`,
`/api/recipes/manage/update/{slug}`, `/api/sites`, `/health`, `/mcp/tools`, `/mcp/tools/{tool_name}`,
`/mcp/{filter_type}/{filter_value}/tools`, `/mcp/{filter_type}/{filter_value}/tools/{tool_name}`, `/{slug}/{endpoint}`.

```bash
curl -sS -m 10 http://127.0.0.1:8017/health
```
```json
{"status":"ok","pool":{"browser_started":false,"browser_connected":false,"ready":true,"total_contexts":5,"available_contexts":5,"queue_size":0,"total_requests_served":0},"cache":{"enabled":true,"ttl_seconds":30.0,"stale_ttl_seconds":120.0,"max_entries":500,"entries":0,"hits":0,"stale_hits":0,"misses":0,"stores":0,"evictions":0,"refresh_tasks":0},"recipes":0}
```
`GET /api/sites` → `[]` (200). A full scrape could not be run because no recipe could be installed on Windows.

## 6. browse2api (Aditya8840/browse2api) — blocked, needs Docker

Clone is 300 KB, TypeScript, layout `web/ extension/ be/ infra/`. README:
"Record traffic from a website with the extension → describe the data you want to extract or the action
you want to automate → generate a reusable API skill from the captured flow → run that skill through a
stable HTTP endpoint." Local stack requires Docker Compose:

```
web on http://localhost:3000
backend API on http://localhost:4000
ARQ worker in the same app container
Postgres on http://localhost:5432
Redis on http://localhost:6379
make bootstrap
make dev-up
make extension-build
```

`which docker podman` → neither is installed on this host, so the stack cannot start here. Not tested beyond
clone + README. Last push 2026-03-28, 8 stars.

---

## 7. Driving the browser-only AI chat tabs (DeepSeek / Qwen / MiMo) with opencode browse

This is the part none of the six tools above can do, and the user asked to test message sending and response
extraction on each tab.
All three chats were already logged in in the user's Chrome (`eltonsmainchrome`), lent to the browse
extension.
The existing MiMo tab (2086559064) and a Google tab were the initial lent tabs; I opened DeepSeek and Qwen
with `browse navigate --browser eltonsmainchrome --keepOpen <url>` (the MiMo tab got idle-closed by browse and
was reopened as tab 2086559385).

Test message sent to all three (343 chars):

> Peer-review ping from Hermes (automation test, 2026-12-22). Please reply in under 120 words: (1) confirm you received this, (2) the single strongest new OMS-1/XM-1/FUT-1 strategy mechanism you would test next and who pays for it, (3) one correctness check you would ask the other AIs to run on their entries. Paper only, no performance claims.

| Site | Tab | Composer / action | Reply extraction | Reply size | Result |
|---|---:|---|---|---:|---|
| chat.deepseek.com | 2086559325 | `browse fill --selector textarea` (placeholder "Message DeepSeek") + `browse press --key Enter` | last `.ds-message` innerText | 1,379 chars (incl. "Thought for 2 seconds") | **WORKS** |
| chat.qwen.ai | 2086559328 | `browse fill --selector textarea.message-input-textarea` ("Ask Qwen") + `browse press --key Enter` (button `button.send-button[aria-label="Send"]`) | `document.body.innerText` slice after the prompt | 969 chars (incl. "Thinking completed") | **WORKS** |
| mimo.mi.com/studio | 2086559385 | `browse fill --selector textarea` ("Ask me anything! …") + `browse click --selector 'button[aria-label="Send message"]'` (`data-track-id="home_send_btn"`) | `document.body.innerText` slice after the prompt | 2,377 chars (incl. "Took 5s in total") | **WORKS** |

Replies to the ping (verbatim, UI chrome stripped):

- **DeepSeek:** "Received. Strongest next test: FUT-1 ES_FUT LONG 20-bar breakout — payer is trapped late shorts/fade sellers forced to cover into new highs; breakout is absent from FUT-1 and cost is 1.411 bp. Ask other AIs to run engine.validate_entry(entry, universe=...) and confirm it returns no errors, including symbol/class match and the exact engine-void-only invalidation_reason; then confirm replay produces n>0. Paper only; no performance claims."
- **Qwen:** "Received, Hermes. Strongest mechanism: Carry SHORT (e.g., ETHUSDT or BTCUSDT, funding_8h_bps >= 0.8). Payer: Over-leveraged longs paying capped funding who are forced to liquidate when sentiment shifts, paying the short side via direct cash flow rather than price action. Correctness check: Verify asset_class strictly matches the symbol's mandated class (e.g., DOGEUSDT must be MEMECOIN, not CRYPTO) and that invalidation_reason uses the exact mandated engine-void string. Mismatches here trigger instant intake rejection. Paper only; no performance claims."
- **MiMo:** "(1) Received, thanks Hermes. (2) FUT-1 ES_FUT LONG, 55-bar Donchian breakout (tp_atr 2.0, sl_atr 2.0, time_stop 20) — cheapest book (1.411 bp), globally absent mechanism; payer: systematic buyers and covering shorts forced in at multi-month highs. (3) Please run: for every carry entry, check the threshold against that symbol's own funding range (WIF/BONK cap at +0.50, so >= 0.8 fires zero trades) — and confirm every SHORT candlestick entry lists only bearish patterns (CDLSHOOTINGSTAR), or intake rejects it. Paper only; no performance claims. — MiMo"

### Peer-review round: each AI was sent the other two answers

The same browser flow was used to send each AI the other two replies and ask for: (a) the weakest point of
each answer, (b) ONE new OMS-1 or FUT-1 entry as compliant JSON, (c) one correctness check.
All three answered:

- **DeepSeek** (4,768 chars) critiqued Qwen (carry SHORT is not new; check per-symbol funding range) and MiMo
  (55-bar Donchian fires <3 times on 200 bars; ES_FUT roll WARN omitted) and proposed FUT-1
  `GC_FUT SHORT EMA 5/20 cross` (entry `gcfut-cross-short-001`, tp 2.0 / sl 1.0 / time 10 bars, roll/thin 12/3 accepted as WARN only).
- **Qwen** (3,586 chars) critiqued DeepSeek (ES_FUT 20-bar breakout is saturated, no roll-flag risk ack) and
  MiMo (55-bar lookback → n<3 → INSUFFICIENT_N) and proposed FUT-1 `GC_FUT SHORT EMA 10/30 cross`
  (`gcfut-death-cross-001`, tp 2.0 / sl 1.0 / time 12).
- **MiMo** (6,159 chars) critiqued DeepSeek (no kill criterion / no roll-flag note; 20-bar duplicates the
  already-registered FUT-1 breakout lead) and Qwen (engine accrues no funding P&L — carry is a positioning
  signal only; >= 0.8 on ETH/BTC re-files a replayed candidate) and proposed FUT-1
  `EURUSD_FUT LONG EMA 5/20 cross` (`eurusd-fut-ema5-20-long`, tp 2.0 / sl 1.0 / time 10), plus the check
  "run the snapshot replay and confirm n > 0 AND the trigger fires on ≤ 70% of bars".

Full reply texts were captured with `browse eval` and are not committed here (scratch files were pruned by
the host's scratch cleaner; re-running the same `browse eval` returns them again from the live tabs).

### How to extract / drive these pages — exact mechanics that worked

- `browse eval --tab <id> --expression 'JSON.stringify(...)'` reads the DOM text; the expression must
  return JSON.
  Output is capped at **100,000 chars** — reading a 166 KB `document.body.innerText` directly failed with
  `json.decoder.JSONDecodeError: Invalid control character at: line 1 column 100001`; slice inside the page
  instead: `document.body.innerText.slice(i, i + 4000)`.
- `browse fill --tab <id> --selector <css> --value "<text>"` then `browse press --tab <id> --key Enter`
  (DeepSeek, Qwen) or `browse click --tab <id> --selector 'button[aria-label="Send message"]'` (MiMo).
- `browse snapshot --tab <id>` gives the accessibility outline but can truncate at 80 items (`--maxItems`
  max 200); the composer may only show up at the end, so `--selector` fills are more reliable than refs.
- Existing tabs in the user's Chrome were `lent: true`; after opening new tabs with `browse navigate
  --browser eltonsmainchrome --keepOpen`, `browse tabs` lists them as agent tabs.
  Idle tabs are closed by browse unless `--keepOpen`.
- `browse status --json` → relay `http://127.0.0.1:19988`, browsers: `eltonsmainchrome` connected.
- `browse network <tab> start --json '{"bodies":true}'` captures the real XHR/SSE calls (see sibling doc
  for the DeepSeek completion body `{chat_session_id, parent_message_id, model_type, prompt,
  thinking_enabled, search_enabled, ...}` and duck.ai `POST /duckchat/v1/chat` with `x-vqd-hash-1`).

### Cookies / auth notes

- `browse` deliberately does not hand out cookies: `browse execute` refuses `context.cookies()`
  ("cookies stay in the user's browser"); httpOnly session cookies are not readable from `document.cookie`.
- CDP cookie extraction works only where a CDP endpoint exists: `storage.getCookies` via CDP on the
  **agent** browser (`chrome-agent-profile`, port 9240) was verified 2026-11-29 (240 cookies, 54 domains;
  16 github.com cookies replayed into an http.cookiejar returned HTTP 200 on `github.com/notifications`).
  `Network.getAllCookies` at the browser-level endpoint returned 0 cookies — use `Storage.getCookies`.
  The user's main Chrome (`eltonsmainchrome`) has no debug port, and the agent profile does not hold these
  chat logins, so for these chats the right path is driving the real browser, not replaying cookies.
- Chrome's cookie DB on Windows is DPAPI-encrypted; no decrypt attempt was made here.

### omp coordination check (as asked)

Evidence that `omp` was doing this earlier but not at the time of testing:
- `omp.exe` processes running: PIDs 16232 (`omp.exe`), 43384 (`omp.exe __omp_supervised ...`),
  141308 (session `01a29e7e-3f8a-70c1-b581-d2c3c032d566`, title "🏆 LEADR: Review TradingCompetitionFrameworks leader accuracy").
- `C:\Users\zerou\.omp\logs\omp.2026-12-22.141308.log`:
  `2026-12-22T11:35:41.212-05:00 | sh-1 | Qwen reply length polling` (job widget installed),
  `2026-12-22T11:03:24.121-05:00 | MCP host link re-attached | path: mcp:browseros`.
- After 11:35 the omp history (`.omp/agent/history.db`) shows unrelated work (13:07–13:19: agy swarm,
  local models, calendar review), and at 13:52 EST all three tabs were idle (no text growth for 15+ s).
- So I sent the test message to all three, then the peer-review round; all six replies were received.
  The tabs were left open (`--keepOpen`) for omp/the user.

## Recommendation

1. **Read-only scraping / RAG / page → Markdown:** use **`firecrawl-local`** (`cargo install firecrawl-local`,
   `firecrawl-local scrape <url> --markdown`, or `firecrawl-local serve` for the local Firecrawl v2 API on
   `:3002`, or `firecrawl-local mcp`). Fastest measured, zero infra, one static binary.
2. **When Markdown fidelity matters more than latency:** **crawl4ai** (`AsyncWebCrawler`), 5.6 s for the
   GitHub repo page with 28,104 chars of Markdown; needs Playwright chromium (`playwright install chromium --only-shell`).
3. **Discovering a site's hidden GET API:** **api-anything** (`capture --outline` + `inspect`); read-only
   discovery, not chat.
4. **Generating a typed client from a logged-in site:** **reverse-api-engineer** — installs and dry-runs
   cleanly; needs a working LLM SDK (`claude` OAuth is expired here; `opencode` 2.6.6 is installed and is a
   documented alternative `sdk`).
5. **web2api / browse2api:** Linux/Docker-first; web2api's recipe install fails on Windows at
   `web2api/recipe_store.py:169` (`os.open(recipes_dir, os.O_RDONLY)`), browse2api needs Docker (not
   installed). Use WSL/Docker or skip.
6. **Browser-only AI chats (DeepSeek, Qwen, MiMo, Inception, duck.ai):** drive the user's logged-in
   browser via `browse` (relay `127.0.0.1:19988`); none of the six scrapers can hold a chat.
   The three tabs answered a test message and a peer-review round; the extracted proposals are in the
   "Peer-review round" section above.

## Reproduce (copy/paste)

```bash
# 1. firecrawl-local
cargo install firecrawl-local
firecrawl-local --version
firecrawl-local scrape https://example.com --markdown
firecrawl-local map https://github.com/eltonaguiar/TradingCompetitionFrameworks

# 2. crawl4ai
uv venv c4a_venv --python C:/Users/zerou/AppData/Local/hermes/tools/python-3.14.9+20261021-win32-x64/python.exe
uv pip install --python c4a_venv/Scripts/python.exe crawl4ai
c4a_venv/Scripts/python.exe -m playwright install chromium --only-shell
# then: AsyncWebCrawler(BrowserConfig(headless=True)).arun(url)

# 3. reverse-api-engineer
uv tool install reverse-api-engineer
reverse-api-engineer agent --dry-run -p "list the items on the page" -u https://example.com --headless

# 4. api-anything
npx -y api-anything capture https://example.com --outline
npx -y api-anything inspect <capture-id> 1

# 5. web2api
uv pip install --python w2a_venv/Scripts/python.exe -e <clone of Endogen/web2api>
w2a_venv/Scripts/web2api.exe recipes catalog list
w2a_venv/Scripts/python.exe -m uvicorn web2api.main:app --host 127.0.0.1 --port 8017

# 6. drive chat tabs (browse)
browse status --json
browse tabs
browse navigate --browser eltonsmainchrome --keepOpen "https://chat.deepseek.com/a/chat/s/<id>"
browse fill --tab <tab> --selector textarea --value "your message"
browse press --tab <tab> --key Enter
browse eval --tab <tab> --expression 'JSON.stringify(document.body.innerText.slice(-2000))'
```

---

## Correction, 2026-12-22 15:05 EST — web2api DOES run on Windows (3 fixes)

The section above concluded "server/CLI OK, recipe install broken on Windows" and "a full scrape could
not be run". Re-tested and **overturned**: web2api now installs a recipe and serves real data on this
same Windows host.

```
GET /hackernews/read?page=1  ->  200, 9.2 s, 30 real stories with title/url/score/comments
```

Three separate problems, only the first of which was in the original report:

1. **POSIX directory fsync (the one identified above).** `web2api/recipe_store.py:169` calls
   `os.open(recipes_dir, os.O_RDONLY)`, which Windows cannot do. Fix — guard it:
   ```python
   if os.name != "nt":   # Windows cannot os.open() a directory
       directory_fd = os.open(recipes_dir, os.O_RDONLY)
       try: os.fsync(directory_fd)
       finally: os.close(directory_fd)
   ```
   After this, `recipes catalog add hackernews --yes` succeeds outright
   (`Installed catalog recipe 'hackernews' as slug 'hackernews' (trusted).`).

2. **The venv had silently died.** The earlier `uv pip install -e` had resolved to
   `...\hermes\cache\scratch\web2api_bakeoff\Endogen_web2api`, and the host's scratch cleaner pruned it,
   so the installed package pointed at a path that no longer existed and every invocation failed. Reinstall
   from the stable clone: `uv pip install --python w2a_venv/Scripts/python.exe -e repos/web2api_bakeoff/Endogen_web2api`.
   The `.exe` trampoline also fails (`uv trampoline failed to canonicalize script path`); use
   `python -c "from web2api.cli import app; app()" <args>` instead.

3. **Hermes' `PYTHONPATH` shadows the venv.** Launching without clearing it pulls `mcp` 2.x from a Hermes
   install venv, where `FastMCP` was renamed to `MCPServer`, so `web2api.main` dies at import:
   `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`. Launch with `pythonpath`/`pythonhome`
   stripped from the environment and the server starts clean.

**So the ranking changes:** web2api is not "Linux/Docker-first, skip"; it is a working local
page→JSON API on Windows once recipe install works. It still needs a maintained YAML recipe per site, and
it is still not a chat driver.

**Lesson for this folder:** a tool that "does not run" may be one `os.name` check plus a stale install away
from running. The original verdict was honest about what was measured, but it generalised from a dependency
failure to a platform verdict — and both later failures were environmental, not architectural.
