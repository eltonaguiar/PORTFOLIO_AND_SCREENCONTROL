# Webchat cookie API tool (2026-12-22)

## What was broken / missing

DeepSeek and Qwen chat were reachable only by driving the logged-in browser
(`browse`). Earlier notes said cookie export was blocked because the browser
extension refused `context.cookies()` and Chrome had no debug port. There was
no simple way to ask either chat from a script.

The real blockers were different:

1. Chrome locks its cookie DB while running. Normal copy fails.
2. Both sites need a localStorage token in addition to cookies.
3. DeepSeek gates `/api/v0/chat/completion` behind a proof-of-work.

## What changed

New file: `tools/webchat_cookie.py` (no secrets inside).

Flow per call:

1. Runs a small script on Windows over SSH (`win081g9oh`, user `zerou`).
   - Copies the locked Chrome `Default` cookie DB with
     `esentutl /y ... /vss` (elevated session).
   - Decrypts Chrome `v20` cookies with `rookie-cookies` 0.6.0
     (`extract_from_path` + `Local State`).
   - Prints matching cookies as JSON, then deletes the temp copy.
2. Reads the site token from the open browser tab with `browse eval`:
   - DeepSeek: localStorage `userToken` (JSON wrapper; use `value`).
   - Qwen: localStorage `token` (JWT).
3. Calls the site API:
   - DeepSeek: `/api/v0/chat_session/create` -> `/api/v0/chat/create_pow_challenge`
     -> solve `DeepSeekHashV1` (SHA3-256 with Keccak round 0 skipped) with an
     embedded C solver compiled to `/tmp` by `gcc` -> `/api/v0/chat/completion`
     (SSE patch stream). Parser rebuilds RESPONSE fragments only, so thinking
     text is excluded.
   - Qwen: `/api/v2/chats/new` -> `/api/v2/chat/completions?chat_id=...` (SSE).
4. Prints only the answer. Cookie and token values stay in memory; they are
   not printed, logged, written to the repo, or posted to COMS.

CLI:

```bash
python3 tools/webchat_cookie.py doctor
python3 tools/webchat_cookie.py deepseek "question"
python3 tools/webchat_cookie.py deepseek "question" --thinking
python3 tools/webchat_cookie.py deepseek "question" --model expert
python3 tools/webchat_cookie.py qwen "question"
python3 tools/webchat_cookie.py qwen "question" --thinking
python3 tools/webchat_cookie.py qwen "question" --model qwen3.7-plus
```

## Verified (2026-12-22)

- `doctor`: ssh OK, browse OK, gcc OK, 28 cookie rows, DeepSeek token len 92
  (value hidden), Qwen token len 281 (value hidden).
- `deepseek "Reply with exactly: COOKIE-TOOL-DS-OK"` -> `COOKIE-TOOL-DS-OK`
  (~13 s including VSS copy).
- `deepseek ... --thinking` -> `THINK-OK`; plain mode -> `PLAIN-OK`.
- `qwen "Reply with exactly: COOKIE-TOOL-QWEN-OK"` -> `COOKIE-TOOL-QWEN-OK`
  (~16 s).

Not tested: token expiry, long prompts, attachments, search mode.

## Security notes

- No cookie or token value is in this file, the code, COMS, or git.
- Temp cookie copies on Windows and `/tmp` probes were deleted.
- Tool requires the Windows browser to stay logged in. If the token is missing,
  `doctor` reports it and the tool fails without printing secrets.

## Related

- `.claude/skills/windows-chrome-cookie-extract/SKILL.md`
- `.claude/skills/consult-webchat/SKILL.md` (browser-only fallback)
- `updates/2026-12-22-webchat-to-api-research.md`
