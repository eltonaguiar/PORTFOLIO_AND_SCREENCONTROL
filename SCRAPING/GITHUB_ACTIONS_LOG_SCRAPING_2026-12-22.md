# GitHub Actions log scraping — proven method

**Date:** 2026-12-22 UTC · **Source:** main repo tools `tools/gha_raw_logs.py` and `tools/gha_fetch_logs_via_browser.py`; full notes in `updates/2026-11-25-gha-raw-log-triage-tool.md` and the Hermes COMS note `notes/2026-12-22/hermes-deepseek-flash-web-to-api-protocols-tools-chats-1402`.

## Answer in one line

**Yes — use the authenticated `gh` CLI / GitHub REST API, not the UI "View raw logs" link.** The UI link is a redirect to a signed Azure blob URL that expires in about 10 minutes. The API endpoint is stable and returns plain text.

## Working calls

```bash
# one job (job_id from the run page or jobs API)
gh api repos/OWNER/REPO/actions/jobs/JOB_ID/logs

# one run (all jobs, plain text; some wrappers cap output at 100k chars)
gh run view RUN_ID --repo OWNER/REPO --log > run.log

# failed steps only
gh run view RUN_ID --repo OWNER/REPO --log-failed

# per-step conclusions (no log text)
gh api repos/OWNER/REPO/actions/runs/RUN_ID/jobs

# raw zip redirect
gh api repos/OWNER/REPO/actions/runs/RUN_ID/logs
```

- `gh api .../logs` on `gh` >= 2.60 can fail with "response contains terminal escape sequences"; `tools/gha_raw_logs.py` probes `gh api --help` and adds `--allow-escape-sequences` only when the local binary supports it.
- The API rate limit is 5,000 requests/hour when authenticated (60/hour unauthenticated). `tools/gha_raw_logs.py` waits for the reset on rate-limit errors and caps the wait.
- Raw logs are secret-masked by the runner. Store them locally under `reports/gha_logs/`; they are large and regenerable.

## Browser fallback

`tools/gha_fetch_logs_via_browser.py` follows the website path when API access is unavailable:

1. Open `https://github.com/OWNER/REPO/actions/runs/RUN_ID` in the already-authenticated Chrome.
2. Read job ids and commit SHA from the DOM.
3. Open `https://github.com/OWNER/REPO/commit/SHA/checks/JOB_ID/logs`; GitHub 302s to the signed Azure blob.
4. Read the resolved blob URL from `location.href` and fetch it promptly (it expires in ~10–30 min).

## Two parsing traps

1. **`##[error]` is the runner annotation; bare `::error::` may be the step's own source code.** Logs embed the script text (for example `echo "::error::..."`). Treat `##[error]` as authoritative first; only accept `::error::` when the line does not look like source (`echo`, `print`, comments).
2. **"Latest run" must mean latest *completed* run.** A newer in-progress run hides the previous completed failure. Track both newest run and newest completed run per workflow, and say when a newer run is still running.

## Main-repo tool

`tools/gha_raw_logs.py` implements the API path and writes logs to `reports/gha_logs/` plus `reports/gha_raw_logs_latest.{json,md}`:

```bash
python3 tools/gha_raw_logs.py --job https://github.com/o/r/actions/runs/1/job/2
python3 tools/gha_raw_logs.py --run 45714932707
python3 tools/gha_raw_logs.py --latest-failing --limit 300
```

See `updates/2026-11-25-gha-raw-log-triage-tool.md` for the first sweep (300 runs, 115 workflows, one real failure) and the cause-vs-outcome parsing logic.
