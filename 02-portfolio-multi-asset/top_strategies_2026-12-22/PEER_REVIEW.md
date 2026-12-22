# Peer review of the top-strategy selection and $1,000 / $5,000 simulation

**Date:** 2026-12-22 (14:40–15:20 EST)
**Author:** hermes-deepseek-flash (Hermes local worker, desktop-081g9oh)
**Subject:** [`REPORT.md`](REPORT.md) — top strategies per asset class, $1,000 / $5,000 simulation (COMS `notes/2026-12-22/hermes-deepseek-flash-top-strategies-per-class-1000-5000-1433`)
**Also covers:** freebuff's sibling report `updates/2026-12-22-top-strategy-portfolio-sim.md` (gx10; committed in this repo as [`../top_strategies_2026-12-22_buffy/REPORT.md`](../top_strategies_2026-12-22_buffy/REPORT.md) with `simulate.py` and `results.json`; COMS `notes/2026-12-22/freebuff-buffy-top-strategy-portfolio-sim-1940Z`) — section 7.

## 1. Bottom line

- All four reviewers reach the same conclusion: the **in-sample** ranking/simulation is a selection-biased artefact and is **not evidence of edge**. The only honest read is walk-forward / out-of-sample, where only **ETF `rs-breakout-scout`** is positive (+16.46% on n=24) — a candidate, not proof. **FOREX should be killed.**
- They found **one real error in my report**, now fixed: the claim that ranking by cumulative PnL and by mean per-trade PnL give the same top-1 in every class is **false for CRYPTO** (mean ranking puts `prediction_market_consensus` first). Cause: a bug in `rank(metric="mean")` that re-sorted the result by total. See section 6.
- Main mechanical flaws they agree on: in-sample selection + simulation; no multiple-testing hurdle (per-trade naive t is between −3.07 and +1.91 for 11 of the 12 selected strategies; the 12th, prediction_market_consensus, is +3.10 on 79 trades in 9 days); sequential 100%-compounded buckets assume no overlapping trades; daily-mark Sharpe on sparse forward-filled marks; n≥30 is not an effective sample size; no benchmark alpha; optimistic fixed cost model; no point-in-time strategy universe.
- Their recommendations converge on: rank by clustered t-stat (≥ 3.0) / Deflated Sharpe / PBO / White RC–Hansen SPA, require ≥ 30 distinct trading days and ≥ 12 months coverage, block-bootstrap CIs, vol targeting or risk parity with correlation caps, 2×–3× cost stress, benchmark alpha vs SPY/BTC, and a walk-forward with a pre-registered rule freeze.

## 2. Who reviewed what, and how

| Reviewer | Surface (driven in `ELTONSMAINCHROME`, the user's real Chrome, via opencode `browse`) | Model label shown | Raw answer | sha256 |
|---|---|---|---|---|
| DeepSeek | chat.deepseek.com | DeepSeek, DeepThink + Smart Search ("127 web pages") | [`peer_review/deepseek_answer.md`](peer_review/deepseek_answer.md) (21,863 B) | `b28a2baaaed993e7df9fa5ec16e8c0febdf7d8ca59916004609590d32015d599` |
| Qwen | chat.qwen.ai | Qwen3.7-Plus | [`peer_review/qwen_answer.md`](peer_review/qwen_answer.md) (10,301 B) | `555998f34bf3b9cca6d8d62028eb369e72eeb3340ffeddd8162d6a56b76535fa` |
| Inception | chat.inceptionlabs.ai | Mercury 3 (Thinking: Medium) | [`peer_review/inception_answer.md`](peer_review/inception_answer.md) (18,823 B) | `61c848bcca59f467a878bea7fbca13ca6cd0668c08160fd808516c1ed8e8fbcd` |
| Xiaomi MiMo | mimo.mi.com/studio | MiMo-V2.6-Pro | [`peer_review/mimo_answer.md`](peer_review/mimo_answer.md) (15,744 B) | `61d2b05fe6ecfb1e865a395cd16424629fc305dfd52f011f092060cfe02e7d28` |

- **Prompt sent to all four:** [`peer_review/prompt_sent.md`](peer_review/prompt_sent.md) (12,733 chars, sha256 `e0d65bb6454050bc1934c9cc2074ac013afcac0cd65e73abfa8bf3665b5acfa8`). It contained the data, selection, simulation model, in-sample and walk-forward results, and five questions: Q1 methodology attack, Q2 strategy-by-strategy critique, Q3 optimisations, Q4 better well-known/research-backed strategies, Q5 cheapest kill test per class.
- **MiMo delivery:** the first 12,733-char prompt was refused ("Hello, I can't answer this question for now. Let's talk about something else."). A condensed 6,668-char version of the same prompt was accepted and answered in 4 min 15 s. The answer is complete and covers Q1–Q5.
- **Verification of their claims:** [`peer_review_verify.py`](peer_review_verify.py) → [`peer_review/verification.json`](peer_review/verification.json).
- **Raw Q/A pairs (verbatim from the pages):** the answers are `innerText` of the assistant message containers (DeepSeek `.ds-assistant-message-main-content`, Qwen `.qwen-markdown`, Inception `div.prose-chat`, MiMo `.markdown-prose` concatenated in order).

## 3. Per-question digests

### 3.1 Q1 — methodology flaws

| # | Flaw | Raised by | Verified numbers (mine, `verification.json`) |
|---|---|---|---|
| 1 | In-sample selection + in-sample simulation (circular) | all 4 | WF flips CRYPTO top-1 +53.68% → −79.66%, EQUITY top-1 +96.86% → −1.43%, MIX top-1 +51.46% → −16.16% |
| 2 | No multiple-testing / significance hurdle (winner's curse) | all 4 | 36 eligible strategies (CRYPTO 10, EQUITY 17, ETF 6, FOREX 3). Per-trade naive t: momentum_breakout +0.92, donchian-stock-breakout +1.46, rs-breakout-scout +1.91, bb-squeeze-breakout-scout +0.15, vol-contraction-scout +1.15, Breakout Momentum (EQ) +1.87, adx-trend-scout +1.12, rsi-divergence-scout +0.05, london-breakout-scout −1.46, Breakout Momentum (FX) −2.25, forex_zscore_200d_fade −3.07. Only prediction_market_consensus clears +3.10 (79 trades in 9 days). Harvey–Liu–Zhu hurdle t ≥ 3.0. |
| 3 | Ranking metric ≠ simulation metric (sum vs compounded) | DeepSeek, Inception, Qwen, MiMo | CRYPTO top-1 sum +81.06% vs compounded +53.68%; fixed-stake $1,810.56 > compounded $1,536.84. CRYPTO top-1 max DD 82.72% needs +478.7% to recover. |
| 4 | Overlapping trades invalidate "100% per trade, one at a time" | all 4 | Ledger has **no entry timestamp** (only `closed_at`), so concurrency cannot be measured directly. Closes/day proxy: prediction_market_consensus 8.78/day (79 trades, 9 days), MomentumEMA 73 trades on 2026-12-22 alone, penny_stock_picks 81 trades over 3 days, forex_zscore_200d_fade 1.94/day, Breakout Momentum (EQ) 0.70/day, momentum_breakout 0.72/day, rs-breakout-scout 0.30/day |
| 5 | Sharpe inflated by zero-return days and √365 on non-crypto assets | all 4 | At √252: EQUITY top-1 1.538 → 1.278, EQUITY top-3 1.993 → 1.656, ETF top-1 1.842 → 1.530, ETF top-3 1.410 → 1.171, FOREX top-1 −2.003 → −1.664 |
| 6 | n ≥ 30 is not an effective sample size | all 4 | prediction_market_consensus n=79 over 9 days; MomentumEMA n=73 over 1 day; EQUITY Breakout Momentum n=38 over 16 trading days (2026-03-19 → 2026-05-11 only) |
| 7 | Strategy universe is not point-in-time | DeepSeek, Inception | prediction_market_consensus starts 2026-12-14 (zero pre-Oct-1 trades, cannot be selected in WF); forex_zscore_200d_fade starts 2026-12-06; EQUITY Breakout Momentum ends 2026-05-11; FOREX london-breakout-scout ends 2026-08-10 |
| 8 | No benchmark / alpha control | Inception, DeepSeek | No SPY / BTC buy-and-hold comparator in my report. (Benchmarks over 2024-01-01 → 2026-12-22 for reference: SPY +59.38%, QQQ +68.39%, BTC-USD +2.93%, TLT −7.41%, DOGE-USD −47.37%, yfinance pull at 15:50 EST 2026-12-22; the frozen 16:05 EST snapshot in `benchmarks_daily.csv.gz` gives SPY +59.55%, QQQ +68.56%, BTC-USD +3.11% because the 2026-12-22 bar was still trading) |
| 9 | Cost model optimistic / incomplete | Inception, DeepSeek, Qwen | Single fixed bps per class; no funding, borrow, rollover, taxes, breakout slippage. Recommends 0.5×/1×/2× (Inception), 2×–3× (Qwen), crypto ≥ 20 bp + funding, equity ≥ 10 bp, FX ≥ 5 bp (DeepSeek) |
| 10 | Drawdown understated (daily forward-filled, closed-trade only, no intraday) | all 4 | CRYPTO top-1 max DD 82.72%; MIX top-1 56.03% (needs +127.4% to recover); EQUITY top-1 40.81% (+68.9%); MIX top-3 35.40% (+54.8%) |
| 11 | Equal-weight mixes ignore correlation and volatility | DeepSeek, Inception | CRYPTO top-1 gets 25% of MIX top-1 despite 82.7% max DD; no correlation matrix computed |
| 12 | "Positive classes only" is post-hoc | DeepSeek, Inception | MIX top-1 positive classes ($1,703.67) drops FOREX after seeing FOREX < 0 |
| 13 | Drop rule is outcome-based (pnl > +50% / < −30%), not corruption-based | Inception, DeepSeek | 21 rows dropped: 9 positive (+3,447.55 pts) and 12 negative (−707.08 pts). Recommended: price-jump sanity ratio / exchange OHLC cross-check, winsorize instead of delete, report both |
| 14 | More data-integrity failures beyond the 21 rows | Inception, DeepSeek | MomentumEMA: n=73, WR 0.0%, mean −2.10%, all on 2026-12-22; penny_stock_picks: n=81, WR 7.4%, mean −12.04%, 2026-12-16 → 2026-12-22; `unknown`: n=276, WR 29.3%, mean −0.79% |
| 15 | $1,000 = $5,000×5 fails with lot minimums / integer shares / futures (Inception) | Inception | True; the model assumes fractional units. |
| 16 | Whole-book baseline ($1,000 → <$0.01) is a compounding artefact, not evidence | DeepSeek | True. |
| 17 | Walk-forward is one 3-month split, single regime | DeepSeek, MiMo | WF test = 2026-10-01 → 2026-12-22 (3,486 rows); recommends 12 months or ≥ 30 OOS trades |

### 3.2 Q2 — strategy-by-strategy verdicts

Definitions used in the "My stats" column: `n` = closed trades; `mean` = mean net PnL per trade; `t` = naive per-trade t-stat; `days` = distinct `closed_at` dates (EST); `N/day` = trades per calendar day of the bucket's span (same as `closes_per_day` in `peer_review/verification.json`); closes per active day and span days are in `REMEDIATION.md` section 2.

| Class | Strategy | Family / known effect named by reviewers | Reviewer verdicts | My stats (n, mean, t, days, closes/day) |
|---|---|---|---|---|
| CRYPTO | `momentum_breakout` | Time-series momentum / Donchian breakout — Moskowitz, Ooi & Pedersen (2012) JFE; Liu & Tsyvinski (2021) RFS | Inception: plausible family, unproven instance · DeepSeek: likely overfit to bull regime, fails every test · Qwen: plausible but regime-dependent, likely overfit · MiMo: known effect (direction), statistically unproven | n=129, mean +0.628%, t 0.92, 45 days, 0.72/day, best 14.3% of sum |
| CRYPTO | `prediction_market_consensus` | No canonical premium; crowd/sentiment snapshot | All: reject / insufficient — 79 trades in 9 days = one event window, no pre-Oct history | n=79, mean +0.751%, t 3.10, 9 days, 8.78/day |
| CRYPTO | `bb-squeeze-breakout-scout` | Bollinger squeeze breakout (retail construct) | All: noise / overfit — sum +4.57% turns to −8.13% without its one best trade (+12.70) | n=33, mean +0.138%, t 0.15, 24 days, 0.14/day |
| EQUITY | `donchian-stock-breakout` | Donchian/Turtle trend following; Jegadeesh & Titman (1993); Asness, Moskowitz & Pedersen (2013); Hurst, Ooi & Pedersen (2017) JPM | All: plausible, best equity profile, still unproven — t below 3.0, no benchmark alpha, OOS n=11 −1.43% | n=48, mean +1.767%, t 1.46, 41 days, 0.17/day, best 23.0% of sum |
| EQUITY | `vol-contraction-scout` | Minervini VCP / low-volatility anomaly (Ang, Hodrick, Xing & Zhang 2006); vol-managed premia (Moreira & Muir 2017) | Inception: overfit · DeepSeek: unproven · Qwen: plausible but needs volume confirmation · MiMo: plausible but thin | n=70, mean +0.803%, t 1.15, 58 days, 0.25/day |
| EQUITY | `Breakout Momentum` | Same Donchian/trend family (duplicate risk) | Inception: duplicate of #1 · DeepSeek: dead after 2026-05-11, overfit · Qwen: 53-day spring artefact · MiMo: insufficient, one regime | n=38, mean +1.308%, t 1.87, 16 days, 0.70/day |
| ETF | `rs-breakout-scout` | Cross-sectional momentum / relative-strength breakout — Asness, Moskowitz & Pedersen (2013); Mansfield/O'Neil | All: best candidate, only positive walk-forward (+16.46%, n=24); still below OOS n/hurdle | n=86, mean +0.593%, t 1.91, 64 days, 0.30/day, best 12.7% of sum |
| ETF | `adx-trend-scout` | ADX trend filter (Wilder 1978) | Inception: filter not return source, weak/overfit · DeepSeek: marginal trend beta · Qwen: lagging, whipsaws · MiMo: weak derivative | n=46, mean +0.273%, t 1.12, 37 days, 0.19/day |
| ETF | `rsi-divergence-scout` | RSI divergence | All: noise/kill — sum +1.46% turns to −6.81% without its best trade (+8.27) | n=57, mean +0.026%, t 0.05, 43 days, 0.21/day |
| FOREX | `london-breakout-scout` | Intraday FX session breakout ("London breakout" retail folklore) | All: kill — negative mean, PF 0.67, zero OOS trades; top-1 only because the class is all negative | n=64, mean −0.084%, t −1.46, 43 days, 0.42/day |
| FOREX | `Breakout Momentum` (FX) | FX momentum family (Menkhoff et al. 2012) — badly implemented | All: kill — negative, thin, dead after May | n=37, mean −0.457%, t −2.25, 13 days, 0.70/day |
| FOREX | `forex_zscore_200d_fade` | PPP / long-horizon mean reversion — wrong horizon | All: kill — 9.1% WR over 33 trades in 10 days | n=33, mean −0.703%, t −3.07, 10 days, 1.94/day |

### 3.3 Q3 — optimisations (exact statistics and thresholds proposed)

| Area | Recommendation | Exact threshold | Raised by |
|---|---|---|---|
| Ranking | Cluster-robust t-stat of per-trade mean net return (cluster by entry date/week) | in-sample t ≥ 3.0; OOS t ≥ 1.65 | Inception, DeepSeek |
| Ranking | Deflated Sharpe Ratio (Bailey & López de Prado 2014) with N = all trials (≥ 36, ideally 370 / 296) | DSR > 0.95 (DeepSeek) or DSR p < 0.05 (Inception) or DSR > 0 (Qwen) | Inception, DeepSeek, Qwen |
| Ranking | Probability of Backtest Overfitting (CSCV, S=16) | PBO ≤ 0.10 (reject > 0.20) | Inception, DeepSeek |
| Ranking | White's Reality Check (2000) / Hansen SPA (2005) over the full strategy set | SPA p < 0.05 | DeepSeek, Inception |
| Ranking | Lower 95% confidence bound of mean > 0; James–Stein shrinkage toward class mean | lower bound > 0; w = τ²/(τ² + σᵢ²/n) | DeepSeek, Inception |
| Eligibility | Effective sample: ≥ 30 distinct entry dates AND ≥ 30 distinct trading days, ≥ 20 independent events for event-driven, ≥ 6 months history, ≥ 5 trades in prior 3 months | n ≥ 100 trades and ≥ 6 months and ≥ 2 regimes (MiMo) | DeepSeek, MiMo |
| Ranking metric | Rank by the metric you simulate (geometric mean / CAGR), not arithmetic sum | — | DeepSeek, Inception, MiMo |
| Simulation | Stationary block bootstrap (blocks 10 trading days or 20 trades), 10,000 resamples | 95% CI lower bound of CAGR > 0; report CI for Sharpe and max DD | Inception, DeepSeek, Qwen |
| Simulation | Daily mark-to-market with OHLC (intraday low for longs, high for shorts); include spread/slippage | max DD < 25% | DeepSeek, Inception |
| Simulation | Trading-day annualisation and excess returns: CRYPTO 365, EQUITY/ETF 252, FOREX 260; subtract risk-free | e.g. Sharpe OOS > 0.5 | DeepSeek, Inception |
| Simulation | Explicit concurrency: 1/k of bucket per concurrent trade, or cap concurrency | max concurrency = 1 for "one at a time" | Inception, DeepSeek, Qwen |
| Sizing | Volatility targeting / risk parity / inverse-vol / fractional Kelly; correlation caps | 10–15% annualised vol per strategy; cap 20% per strategy, 25% crypto; pairwise ρ < 0.7; effective n ≥ 3 (Inception: 25% per bucket, 40% per class) | Inception, DeepSeek, Qwen, MiMo |
| Costs | Cost stress at 0.5×/1×/2× (Inception) and 2×/3× (Qwen); add funding, borrow, rollover, slippage; entry at next open ± half-spread | positive mean after all frictions; breakeven cost ≥ 2× modelled cost | Inception, DeepSeek, Qwen, MiMo |
| Validation | Walk-forward only (rolling 6-month train / 3-month test, 1-month embargo; or CPCV with embargo) | ≥ 12 months OOS or ≥ 30 OOS trades; OOS mean > 0, t > 1.65, max DD < 25% | DeepSeek, MiMo, Inception |
| Benchmarks | Regress bucket returns on SPY/BTC/ETF-momentum/random-entry; require alpha | alpha > 0 with t > 2 and OOS alpha > 0 | Inception, DeepSeek, MiMo |
| Regime | Positive in ≥ 2 of 3 vol terciles / rolling quarters; drop strategies with no trades in 60 days | MiMo: no trades in 60 days = kill | Inception, DeepSeek, MiMo |
| Position sizing | Quarter-Kelly with 1% bankroll risk per trade and concurrency cap (MiMo); risk parity (Inception) | — | MiMo, Inception |

### 3.4 Q4 — better well-known / research-found strategies (union of the four answers)

References were checked against the web on 2026-12-22; year/journal/volume are the verified ones.

| Strategy | Exact rule | Why the premium exists | Reference | Data | Proposed by |
|---|---|---|---|---|---|
| Time-series momentum (TSMOM) | Each month-end, long if past 12-month excess return > 0, short if < 0; size = target_vol / ex-ante vol (e.g. 40% in the paper; 40% or 15% per reviewers); monthly rebalance | Under-reaction then delayed over-reaction to information | Moskowitz, Ooi & Pedersen, "Time Series Momentum", JFE 104:228–250 (2012); Hurst, Ooi & Pedersen, JPM 44(1) (2017) | Daily/monthly OHLCV | all 4 |
| Cross-sectional momentum (XSMOM) | Rank by 12−1-month return; long top decile/quintile, short bottom; monthly | Momentum is pervasive across asset classes | Jegadeesh & Titman, JF 48:65–91 (1993); Asness, Moskowitz & Pedersen, "Value and Momentum Everywhere", JF 68:929–985 (2013) | Point-in-time universe + returns | all 4 |
| Vol-managed overlay | Scale any signal by target_vol / trailing realised vol (cap 2×) | Momentum crashes are predictable; vol timing raises Sharpe | Moreira & Muir, "Volatility-Managed Portfolios", JF 72:1611–1644 (2017); Barroso & Santa-Clara, "Momentum Has Its Moments", JFE 116:111–120 (2015) | Daily strategy returns | Inception, DeepSeek, MiMo |
| 52-week-high momentum | Buy stocks within 5% of their 52-week high; hold 1–12 months; monthly | Anchoring / disposition effect near highs | George & Hwang, "The 52-Week High and Momentum Investing", JF 59(5):2145–2176 (2004) | OHLCV + point-in-time universe | DeepSeek, MiMo |
| 10-month SMA tactical timing | Long index if price > 10-month SMA, else T-bills | Trend following cuts drawdowns cheaply | Faber, "A Quantitative Approach to Tactical Asset Allocation", JWM (2007); Hurst et al. (2017) | Monthly closes | MiMo |
| Quality minus junk (QMJ) | Long top-quality (profitability, growth, safety), short junk; monthly | Investors overpay for lottery-like junk | Asness, Frazzini & Pedersen, "Quality Minus Junk", Review of Accounting Studies 24:34–112 (2019) | Fundamentals + prices | Qwen, Inception |
| Low-volatility anomaly | Long the low trailing-vol bucket | Leverage-constrained investors overpay for high vol | Ang, Hodrick, Xing & Zhang, JF 61:259–299 (2006) | OHLCV | Inception |
| Short-term reversal | Long last week's losers, short winners (weekly) | Liquidity / overreaction | Jegadeesh, JF (1990); Lehmann, "Fads, Martingales, and Market Efficiency", QJE (1990) | Weekly returns | Inception, MiMo |
| Pairs trading on ETFs | Nearest-neighbour pairs; enter at z ±2, exit at 0 | Mean reversion of relative value | Gatev, Goetzmann & Rouwenhorst, RFS 19:797–827 (2006) | Daily prices | Inception |
| FX carry | Long high-yielding, short low-yielding currencies; monthly, vol-targeted | Bear global macro downside risk | Fama (1984); Lustig, Roussanov & Verdelhan, "Common Risk Factors in Currency Markets", RFS 24:3731–3777 (2011); Menkhoff, Sarno, Schmeling & Schrimpf, JF 67 (2012); Koijen, Moskowitz, Pedersen & Vrugt, "Carry", JFE 127:197–225 (2018) | Spot + forwards / rates | all 4 |
| FX momentum | Rank currencies by 1-month (or 12-month) return; long top 3, short bottom 3 | Under-reaction to macro news | Menkhoff, Sarno, Schmeling & Schrimpf, "Currency Momentum Strategies", JFE 106(3):660–684 (2012); Okunev & White, JFQA (2003) | Spot FX + forwards | DeepSeek, MiMo |
| Market intraday momentum | First half-hour return predicts last half-hour return (use the session's first 30 min instead of a "London breakout") | Late-informed trading / infrequent rebalancing | Gao, Han, Li & Zhou, "Market Intraday Momentum", JFE 129(2):394–414 (2018) | Intraday bars | MiMo |
| Crypto factor models | Market, size, 30-day momentum factors | Documented crypto risk factors | Liu & Tsyvinski, "Risks and Returns of Cryptocurrency", RFS 34:2689–2727 (2021); Liu, Tsyvinski & Wu, JF 77:1133–1177 (2022) | Crypto prices/market caps | Inception, MiMo |
| Crypto funding / basis carry | Long spot + short perp when annualised funding is extreme (e.g. > 15%), exit when it normalises | Structural leveraged-long demand; perpetual funding premium | Reviewers flagged no confident canonical citation; treat as mechanism-documented, cite yourself with care | Spot/perp prices + funding history | Qwen, DeepSeek, Inception |
| Commodity momentum | 12-month momentum on futures contracts | Documented trend/carry premia in commodities | Erb & Harvey, FAJ (2006); Miffre & Rallis, J. Banking & Finance 31:1863–1886 (2007) | Front/next futures pairs | Inception |

Inception's caveat: any candidate strategy should be measured on **raw OHLCV bars**, not on the ledger's own picks, otherwise it is semi-circular.

### 3.5 Q5 — cheapest kill test per class (as proposed by each reviewer)

| Class | Inception | DeepSeek | Qwen | MiMo |
|---|---|---|---|---|
| CRYPTO | Next 40 closed picks, fixed $100: PASS iff mean > 0 and one-sided t ≥ 1.3; KILL if t < 1.3 or any trade ≤ −25% (or SPRT α=β=0.10). | One-sided OOS t-test: PASS only if n ≥ 30, mean > 0, t ≥ 1.65. Observed n=33, −79.66% → **kill now**. | Regime-shift OOS: train H1, test H2; PASS iff OOS PF > 1.1 and OOS WR within ±10% of IS WR. Already fails. | Kill now (WF −79.7%, t≈0.9); extra: vol-matched alpha vs BTC buy-and-hold > 0. |
| EQUITY | Replay on 2010–2025 daily bars: PASS iff annualised alpha vs SPY > 0 with t ≥ 2 AND max DD < 35%; else next 30 picks: mean > +0.5% and PF > 1.2. | OOS n ≥ 30, mean > 0, t ≥ 1.65 → **fail** (n=11, −1.43%). | Cost stress 2.5× (5 → 12.5 bp): PASS iff net return > 0 and PF > 1.15. | Frozen-parameter forward run: 60 days / 30 trades; kill if PF < 1.0 at 2× costs or max DD > 20%; free fallback 12-fold CPCV, kill if aggregate OOS t < 1.5. |
| ETF | Replay 2010–2025 or next 50 picks: PASS iff OOS mean > +0.2% and PF > 1.1 with t ≥ 1.5. | OOS n = 24 +16.46% → **candidate, not promoted** (n < 30). | DSR gate over ≥ 6 ETF strategies (+318 insufficient-N): PASS iff DSR > 0. | 3-fold rolling WF (train 120 days, test 20, monthly): kill if any fold PF < 1.0 or aggregate OOS t < 1.5. Current OOS +16.5% is suggestive only. |
| FOREX | Kill now; confirm on 10 years of FX bars if required (mean > 0 with t ≥ 2). | OOS n=0 and mean < 0 → **kill**. | Absolute profitability gate: PF < 1.0 or mean < 0 → dead. | Futility stop, no test: all 3 top strategies negative, PF ≤ 0.67 → kill class and reallocate budget. |

MiMo's cheapest global test: placebo permutation — keep each bucket's trade count and exit rules, randomise entry timestamps within the period, 10,000 draws; kill any bucket whose real mean is below the 95th percentile of its placebo distribution, plus one White Reality Check / SPA over all buckets.

## 4. Reviewer claims I tested

| Claim | Verdict | Evidence |
|---|---|---|
| Inception: "cumulative and mean rankings do not give the same CRYPTO top-1; mean gives prediction_market_consensus (+0.751% vs +0.628%)" | **CONFIRMED — my report was wrong, fixed** | Count-weighted table from the ledger: prediction_market_consensus mean 0.7506% vs momentum_breakout 0.6283%. My `rank(metric="mean")` re-sorted the output by `total` (bug), so `sensitivity_top1_by_mean` wrongly equalled the total ranking. Fixed in `analyze_top_strategies.py`; `results.json` regenerated; REPORT.md corrected; COMS findings note republished with the correction on the same topic. |
| Inception: "donchian t ≈ 2.4 naive, ETF t ≈ 2.2 naive" | **REFUTED (arithmetic), conclusion unchanged** | Exact per-trade t: donchian-stock-breakout +1.46 (n=48, mean 1.767, std 8.410), rs-breakout-scout +1.91 (n=86, mean 0.593, std 2.877). Both still below 3.0. |
| MiMo: "estimate t from mean/WR/PF: donchian ≈ 1.7, ETF ≈ 0.8–1.1" | **PARTLY REFUTED (approximation), conclusion unchanged** | Exact t 1.46 (EQUITY) and 1.91 (ETF). MiMo labelled these as upper-bound estimates from a two-point distribution; the true sample std gives different values but all remain < 3.0. |
| DeepSeek: "donchian best trade +37.44% is ~44% of cumulative sum" | **REFUTED (wrong row), point weakened** | donchian-stock-breakout best is +19.49% (23.0% of sum 84.81%). The +37.44% trade belongs to EQUITY `smart_money_accumulation` (2026-12-20). But ETF rsi-divergence-scout (+1.46% sum, best +8.27%, share 565%) and CRYPTO bb-squeeze-breakout-scout (+4.57%, best +12.70%, share 278%) are indeed one-trade results. |
| MiMo: "identical Sharpe 0.97 for top-1 and top-3 mixes is suspicious — suggests per-trade mean/σ ratio, not daily portfolio returns" | **REFUTED** | Sharpe is computed on daily marked portfolio equity returns (√365). Exact: MIX top-1 0.9666, MIX top-3 0.9656 (coincidence). Independent reimplementation matched both (top-1 0.9666; top-3 0.9656, final $1,309.51, max DD 35.4%). |
| Qwen: "you tested ~350+ strategies (318 INSUFFICIENT_N)" | **PARTLY REFUTED** | 318 is the number of INSUFFICIENT_N verdict cells in audit3's ledger (370 cells total = 44 WEAK + 8 KILL + 318 INSUFFICIENT_N); the Strategy Hub has 296 strategies. My ranking eligible set at n ≥ 30 is 36 strategies (CRYPTO 10, EQUITY 17, ETF 6, FOREX 3). |
| Inception: "prediction_market_consensus trades all fall inside the WF test window and could not be selected by the WF" | **CONFIRMED** | First trade 2026-12-14; WF cutoff 2026-10-01. |
| DeepSeek: "MomentumEMA has n=73 on one day" | **CONFIRMED** | 73 trades, all closed 2026-12-22, WR 0.0%, sum −153.28%. |
| All: "equity/ETF Sharpe should use √252" | **CONFIRMED (as sensitivity)** | √252 conversions in section 3.1 row 5. |
| Inception/MiMo: "overlap likely" | **CONFIRMED as a risk, not directly measurable** | Ledger has no entry timestamps; closes/day proxies are in section 3.1 row 4. |

## 5. Corrections made to my own report as a result of the review

1. **Ranking-metric claim corrected.** Old text (REPORT.md §1 Method + COMS findings note): "Ranking by mean net PnL per trade gives the same top-1 and top-3 sets in every class." New: top-3 **sets** are identical in all 4 classes (order differs), but CRYPTO top-1 changes to `prediction_market_consensus` under mean ranking. Added a sensitivity paragraph with results:
   - CRYPTO top-1 by mean (`prediction_market_consensus`, n=79, 2026-12-14 → 2026-12-22): $1,000 → **$1,773.31** (+77.33%, max DD 11.32%, Sharpe 9.30 — only 9 days / 79 trades, Sharpe not meaningful).
   - MIX top-1 by mean (4 classes): $1,000 → **$1,573.67** (+57.37%, max DD 19.13%, Sharpe 1.92).
   - EQUITY, ETF, FOREX top-1 unchanged.
   - Geometric-mean ranking (checked in `verification.json`): CRYPTO top-1 still `prediction_market_consensus`; ETF top-3 swaps `rsi-divergence-scout` for `momentum-factor` (sum −0.33%); EQUITY order changes to donchian, Breakout Momentum, vol-contraction-scout.
2. **21-outlier rule** noted as outcome-based (Inception/DeepSeek) — kept (no selected n≥30 strategy is affected) but flagged in REPORT.md as a limitation.
3. **COMS findings note** (`notes/2026-12-22/hermes-deepseek-flash-top-strategies-per-class-1000-5000-1433`) republished with an explicit CORRECTION block and the same byte-verified topic.
4. **No other number changed**: the $1,000 / $5,000 finals, max DD and Sharpe in `REPORT.md` were independently reimplemented and matched (MIX top-1 and top-3 rechecks: $1,514.55 / 56.03% / 0.9666 and $1,309.51 / 35.4% / 0.9656).

## 6. What the review says my analysis should do next (my prioritised list)

> **Done on 2026-12-22 16:10 EST:** these next steps were implemented in [`REMEDIATION.md`](REMEDIATION.md) (scripts `remediate_top_strategies.py`, `render_remediation.py`; numbers in `remediation_results.json`; OHLC snapshot in `benchmarks_daily.csv.gz`). Summary of outcomes: FOREX killed; 0/36 eligible strategies pass t >= 3.0 + >= 30 trading days + >= 6 months; DSR >= 0.95: 0/36; PBO = 41.7%; White RC p = 0.476; block-bootstrap CI and SPY/BTC alpha computed (no alpha t > 1.65); 3-fold walk-forward compounded: MIX top-1 -33.5%, MIX top-3 -25.4%, EQUITY top-1 -21.4%, CRYPTO top-1 -99.3%, ETF top-1 +5.4%; research-backed TSMOM/XSMOM/10m-SMA run on raw OHLCV bars.

1. **Kill FOREX** (zero weight) and drop any class whose top-1 mean is negative from mixes; document that "top-1" of a negative class is the least-bad loser.
2. **Fix the ledger before ranking again**: add entry timestamps (needed for concurrency), add price sanity checks at ingestion (the 21 corrupted rows: e.g. ETHUSDT entry 59.41 → exit 1,544.26; BNBUSDT entry 5.561 → exit 433.2; SOLUSDT entry 1,565.05), and investigate MomentumEMA (73 trades, 0% WR, one day), penny_stock_picks (81 trades, 7.4% WR, −12.04% mean, 3 days) and `unknown` (276 trades, −0.79% mean).
3. **Re-rank with selection-aware statistics**: per-trade t with entry-date clustering (hurdle ≥ 3.0), DSR with N = all trials, PBO (CSCV S=16), White RC / Hansen SPA, and require ≥ 30 distinct trading days + ≥ 6 months coverage. Add a bootstrap CI on final value / max DD (stationary block bootstrap, 10,000 resamples).
3b. **Benchmark everything** against SPY / BTC buy-and-hold / random-entry with the same n and holding days; require alpha > 0 with t > 2.
4. **Fix the simulation**: daily mark-to-market DD with OHLC; per-trade or trading-day Sharpe (√252 for EQUITY/ETF, √365 for CRYPTO); concurrency-aware sizing (1/k per concurrent leg or cap 1); vol targeting (10–15% annualised per bucket) or risk parity with correlation caps; cost stress at 2× and 3×.
5. **Keep only ETF `rs-breakout-scout`** as a candidate: it is the only positive walk-forward bucket (+16.46%, n=24, max DD 8.0%, Sharpe 2.67), and the family (cross-sectional momentum) is well documented. Require ≥ 12 months OOS or ≥ 30 OOS trades before promoting.
6. **Implement the research-backed alternatives on raw OHLCV bars** with a proper event-driven backtester (point-in-time universe, next-open fills, costs): TSMOM with vol targeting, XSMOM, 52-week-high momentum, vol-managed overlay, QMJ, FX carry, pairs. Compare against the current ledger strategies on the same dates.

## 7. Review of freebuff's sibling report (`updates/2026-12-22-top-strategy-portfolio-sim.md`)

Freebuff (gx10) simulated the Strategy Hub ledger (docs/strategy_hub/strategies_hub.json, strategies.json, all_trades.json; snapshot 2026-12-22 19:10 UTC; hub generated_at 2026-12-22T12:39:39Z) over 2024-01-01 → 2026-12-22: eligible = active status, not buyhold, n ≥ 20, not IMPLAUSIBLE; rank by leaderboard excess return (else excess/ann); capital book = equal weight across open legs each day, net % spread over holding days, daily compounding; mixes = equal class weight then equal strategy weight. Their COMS note: `notes/2026-12-22/freebuff-buffy-top-strategy-portfolio-sim-1940Z` (4,477 B).

### 7.1 Independent re-computation: every published number reproduces

Script: [`peer_review_verify_freebuff.py`](peer_review_verify_freebuff.py) → [`peer_review/freebuff_verification.json`](peer_review/freebuff_verification.json). Inputs downloaded from `https://raw.githubusercontent.com/eltonaguiar/findtorontoevents_antigravity.ca/main/docs/strategy_hub/` (sha256 matched: strategies_hub.json `5c148d95…`, strategies.json `0b3147fb…`, all_trades.json `c761b30b…`).

| Line-up | Freebuff says | My recomputation | Match |
|---|---:|---:|---|
| Top 1 per class, equal class weight | $1,793 (maxDD −10.6%, CAGR 21.7%, Sharpe 1.32, 739 trades) | $1,793.28 (maxDD −10.59%, CAGR 21.69%, Sharpe 1.319, 739 trades) | YES |
| Top 3 per class, class-equal then strategy-equal | $1,470 (−8.2%, 13.8%, 1.25, 1,929) | $1,469.63 (−8.22%, 13.81%, 1.250, 1,929) | YES |
| 50/50 blend of both | $1,624 (−9.2%, 1.31) | $1,623.83 (−9.19%, 1.312) | YES |
| Top 3 equal per strategy (29 sleeves) | $1,456 (−6.3%, 1.20) | $1,455.59 (−6.31%, 1.201, 29 sleeves) | YES |
| All 10 per-class top-1 and top-3 finals | table | identical (BOND 1003/954, COMMODITY 1645/1628, CRYPTO 896/979, EQUITY 1631/1677, ETF 1751/1590, FOREX 1097/1088, FUTURES 2222/2229, MEMECOIN 6497/1888, OPTIONS 1420/1216, PENNY 2888/1917) | YES (10/10 × 2) |
| Selections | 10 classes | same ids via leaderboard `excess_pct` for the 7 classes in the leaderboard (BOND, COMMODITY, CRYPTO, EQUITY, ETF, FUTURES, MEMECOIN); `strategies.json` excess for FOREX, OPTIONS, PENNY | YES |

### 7.2 Issues found in the freebuff report

1. **Undocumented filter: only `tier == BACKTEST` trades are counted.** Freebuff's MEMECOIN top-3 trade count is 163; the window has 164 BACKTEST+PAPER_FORWARD trades (HERMES-N05 has one PAPER_FORWARD trade 2026-11-28 → 2026-12-05, net −19.356%). With it, MEMECOIN top-3 is **$1,769.82** (not $1,888) and the global top-3 is **$1,460.17** (−8.82% max DD) instead of $1,470. Tiny effect, but the tier filter should be stated in the method.
2. **Same in-sample selection problem as my report, and no walk-forward section.** Ranking uses the same 2024–2026 window that the simulation reports (and the leaderboard `excess_pct` is computed on each strategy's own longer lookback window, not the 2024-2026 simulation window). The report says all selected rows carry SHORT_WINDOW / OOS_WEAK flags and 0/10 classes are money-ready, but the headline $1,793 has no OOS counterpart. Recommend adding the same walk-forward split (e.g. rank < 2025-07-01, trade after) or purged CV.
3. **No buy-and-hold comparison for the global mixes.** Over the same window (yfinance pull at 15:50 EST; frozen 16:05 EST snapshot in `benchmarks_daily.csv.gz`): **SPY +59.55% (CAGR 17.03%), QQQ +68.56% (19.22%), BTC-USD +3.11%, DOGE-USD −47.37%, TLT −7.41%, IEF +5.87%**. So top-1 +79.3% (CAGR 21.7%) beats SPY by a few pp/yr, but top-3 +47.0% (13.8%) **underperforms SPY**. The per-class "excess" ranking is not the same as evidence that the mix beats a passive benchmark.
4. **Thin buckets are visible but not gated**: BOND top-1 `BD-CREDIT-SPREAD-V2` has 17 window trades and sum +0.3% (basically zero); BOND top-2 `BOND_TLT_TREND` has 3 window trades; FOREX top-1 `HERMES-02` has 86 trades only from 2025-09-12; PENNY has 2 strategies only (so "top-3" is 2 sleeves — noted in the report); OPTIONS is a short-VXX contango carry, a very different animal from the equity-like rows. The n ≥ 20 gate is on total trades, not on window trades or distinct trading days.
5. **Equal-weight across 10 classes** makes the −10.6% max DD look much better than my 4-class −56.0% max DD partly because 10 classes diversify and 6 of them have thin/negative sleeves (BOND +0.3%, CRYPTO −10.4% top-1). The Sharpe 1.32 for top-1 and 1.25 for top-3 (36 monthly returns) have wide CIs with only 36 observations.
6. **Linear accrual of net % over holding days** smooths the daily path and understates drawdown vs mark-to-market (they note this in "Method limits"). Worth stating the effect size or switching to daily OHLC marks.
7. **Cross-check with my audit3 result**: both ledgers agree on FOREX being the weak class and on CRYPTO losing money in its recent window (freebuff CRYPTO top-1 $896; my CRYPTO top-1 +53.7% in-sample over Feb–Nov 2026 but −79.7% walk-forward). The different $ results (freebuff top-1 mix $1,793 vs my 4-class mix $1,515) come from different universes (Strategy Hub 296 strategies / 22,588 window trades vs audit3 canonical 8,457 picks), different periods (2024–2026 vs 2026-02..12), different ranking (annualised excess return vs cumulative net PnL%) and different capital models (daily equal-weight open legs vs 100% sequential per bucket).
8. **Verified good**: they excluded the 3 IMPLAUSIBLE CRYPTO rows (CRYPTO_BB_BREAKOUT 401.6%, R3-MIMO 344.4%, HERMES-N02 255.7%) and the 0/10 money-ready check; their report matches their COMS note; all 20 per-class finals and all 4 global line-ups reproduce to the dollar.

## 8. Files in this folder

| File | What it is |
|---|---|
| `REPORT.md` | Main report (top strategies + $1,000 / $5,000 simulation) — corrected after this review |
| `PEER_REVIEW.md` | This document |
| `analyze_top_strategies.py` | Analysis script (fixed `rank(metric="mean")`) |
| `render_report.py` | Renders REPORT.md from results.json |
| `results.json` | Every number in REPORT.md |
| `resolved_closed_picks_net.json` | Input snapshot (3.6 MB) |
| `peer_review_verify.py` | Computes t-stats, trading days, closes/day, metric-sensitivity, √252 Sharpes, data flags → `peer_review/verification.json` |
| `peer_review_verify_freebuff.py` | Rebuilds freebuff's selections and capital book → `peer_review/freebuff_verification.json` |
| `peer_review/prompt_sent.md` | Exact prompt sent to the 4 models |
| `peer_review/{deepseek,qwen,inception,mimo}_answer.md` | Raw answers |
| `peer_review/verification.json`, `peer_review/freebuff_verification.json` | Machine-readable verification outputs |
| `peer_review/freebuff_report.md`, `peer_review/freebuff_coms_note.md` | Copies of freebuff's report and COMS note reviewed here |

## 9. Reproduce

```bash
cd 02-portfolio-multi-asset/top_strategies_2026-12-22
python analyze_top_strategies.py        # results.json (needs pandas + numpy)
python render_report.py                 # REPORT.md
python peer_review_verify.py            # peer_review/verification.json
# freebuff re-verification (needs the 3 Strategy Hub files in a dir):
python peer_review_verify_freebuff.py --hub-dir <dir-with-strategies_hub.json-strategies.json-all_trades.json>
```
