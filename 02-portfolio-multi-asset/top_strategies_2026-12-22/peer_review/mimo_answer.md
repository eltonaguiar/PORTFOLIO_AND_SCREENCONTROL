This is a solid, honest ledger — the walk-forward honesty and the "0 PROVEN" outcome suggest the process isn't lying to you. But the analysis has a fatal statistics problem hiding under clean-looking numbers. I'll go through all five parts, and you'll see they connect: the math in Part 1 determines the verdicts in Part 2 and the thresholds in Part 3.

1. Methodology flaws

A. The central flaw: ranking by cumulative PnL with n≥30 across ~370 buckets

Your gates classify 370 buckets (0 + 44 + 8 + 318). Ranking by cumulative net PnL% and then simulating the winners is textbook selection bias (winner's curse). Under a pure null, the best of 370 independent buckets will show a t-statistic around 3.0 by luck alone; the family-wise 5% Bonferroni threshold is ≈ 3.8, and Harvey–Liu–Zhu's multiple-testing standard for new factors is |t| ≥ 3.0. Your winners are nowhere near that.

I can show this directly. From mean, win rate, and profit factor you can recover the implied per-trade distribution (treating wins/losses as two-point; this understates true variance, so the t-stats below are upper bounds):



Bucket	Mean	WR	PF	n	Implied avg W/L	Implied σ/trade	t (upper bound)
CRYPTO momentum_breakout	+0.628%	48.1%	1.18	129	1.27	≈7.6%	≈0.9
EQUITY donchian-stock-breakout	+1.767%	56.2%	1.65	48	1.29	≈7.0%	≈1.7
ETF rs-breakout-scout	+0.593%	—	1.62	86	—	~6–7% (est.)	≈0.8–1.1
CRYPTO bb-squeeze	+0.138%	—	—	33	—	—	<0.3

Worked example (CRYPTO momentum_breakout): PF = 1.18 and WR = 48.1% imply avg win/loss ratio ≈ 1.27, so avg loss ≈ 6.7%, avg win ≈ 8.6%; σ ≈ p(1−p)(W+L)² ≈ 7.6%; t = 0.628 / (7.6/√129) ≈ 0.9. Every flagship strategy is statistically indistinguishable from noise. That is consistent with "0 PROVEN" — your gates are working, but your simulation is laundering noise into dollar PnL.

B. Ranking metric itself is wrong

Cumulative PnL conflates edge, frequency, and variance. A high-variance strategy with n=129 will beat a steadier one with n=33 in cumulative terms by luck. Rank by per-trade mean t-statistic (with block bootstrap), or deflated Sharpe (Bailey–López de Prado) with N_trials = 370, or expectancy per unit of drawdown.
Holding periods aren't normalized. prediction_market_consensus: 79 trades in 9 days (8.8/day) vs. Breakout Momentum: 38 trades in 53 days. Per-trade means across different holding horizons are apples-to-oranges; use return per day of exposure or per-annum capital-normalized PnL.
Regime confounding. Breakout Momentum (53 days) and prediction_market_consensus (9 days) each sample essentially one regime. Effective regime count n_regime = 1 regardless of trade count. A strategy observed in 9 days cannot be ranked against one observed in 309.
Corrupt-row removal: 21 rows (0.25%) is fine, but audit whether corruption clustered in one strategy/period — if extreme prices are more likely flagged, removal is informative and biases survivors.

C. Simulation flaws

Compounding 100% per trade in close order is physically impossible and mathematically misleading. You have 8,457 trades over 309 days ≈ 27 signals/day — positions overlap, so "V ← V(1+p)" serial-compounding ignores concurrency. You cannot bet the whole bankroll simultaneously on 5 open trades. Also note: 100%/trade is approximately full Kelly on the inflated edge estimate (f* = μ/σ² ≈ 0.628/58 ≈ 1.08 for the crypto bucket) — sizing that guarantees blow-up when the edge estimate is even slightly too high, which it is.
Sanity-check flag: per-trade means of 63–177 bps on ~2.5-day holds imply ~100%+ annualized before costs. Documented anomalies earn 5–15 bps/day. Numbers that large are usually variance luck or look-ahead.
Execution timing: if the signal is computed on the close and filled at that same close, that's look-ahead. Fill at next bar's open ± half-spread + slippage as a function of participation in bar volume (cap at ~1% of bar volume).
Sharpe inconsistency: identical Sharpe 0.97 for the top-1 mix (terminal 
1
,
514
,
𝐷
𝐷
56
1,514,DD561,309, DD 35%) is mathematically suspicious — suggests a per-trade mean/σ ratio rather than Sharpe of daily portfolio returns. Compute Sharpe on daily mark-to-market portfolio returns; that's the only comparable number.
No benchmarks. Each class needs a passive control: BTC/ETH buy-and-hold (vol-matched) for CRYPTO, SPY for EQUITY, sector-ETF basket for ETF, cash for FOREX. $1,537 in crypto may be beta, not alpha.
"Net of costs" needs a stress test: report every result at modeled costs and at 2× costs. Crypto taker + spread + funding ≈ 10–20 bps round trip; a 63 bps edge with 48% WR is fragile to slippage misspecification.

D. Walk-forward and gates

The walk-forward is a single holdout split, not walk-forward. One split is high-variance — but the crypto sign flip (−79.7%) after a dominant in-sample showing is exactly the signature of overfitting, and it should update you hard.
FOREX 0 trades OOS means the signals stopped firing — regime-dependence, not validation.
ETF OOS +16.5% with n=24 is directionally encouraging but too small to conclude (t on 24 trades ≈ 1.2 at best).
Top-3 mixes include net-negative strategies (all three FOREX entries). "Top-3" of a pool with no positive strategy is just adding noise and cost.

2. Strategy-by-strategy verdicts



Strategy	Verdict	Reasoning
CRYPTO momentum_breakout	Known effect (direction), statistically unproven	Breakout/trend entries proxy for time-series momentum, which is the best-documented crypto effect. Profile is internally consistent with trend-following (WR<50%, PF>1, right-skew). But t≈0.9 and walk-forward −79.7%: currently a WEAK bucket at best.
CRYPTO prediction_market_consensus	Insufficient — effectively one bet	79 trades in 9 days is one event window, not a sample. n_regime=1. No ranking slot until observed across ≥6 months.
CRYPTO bb-squeeze-breakout-scout	Noise	Volatility-compression-then-expansion is a plausible microstructure story (Lo–Mamaysky–Wang find some patterns informative), but +0.138% on n=33 is t<0.3. Kill on futility.
EQUITY donchian-stock-breakout	Known effect, plausible edge, unproven	Donchian breakout = TSMOM/52-week-high family — the most robust equity anomaly family. WR 56% + PF 1.65 is the healthiest profile in the ledger. t≈1.7: keep under monitoring, do not promote.
EQUITY vol-contraction-scout	Plausible but thin	Timing edge around vol compression has weak academic support at trade level; n=70 over what window? Needs regime coverage check.
EQUITY Breakout Momentum	Insufficient	53 days = one regime, possibly one trend. Confounded with market beta over that window.
ETF rs-breakout-scout	Known effect, best candidate	Relative strength + breakout on ETFs is cross-sectional momentum — the single most-replicated anomaly in finance. PF 1.62, and the only positive walk-forward sign (+16.5%). Still t<1.2 OOS.
ETF adx-trend-scout	Weak derivative of trend-following	Same family, less direct evidence, thin sample.
ETF rsi-divergence-scout	Kill	Mean +0.026% is economically dead before costs. RSI divergence has essentially no academic replication.
FOREX london-breakout-scout	Kill	Trader folklore; PF 0.67, negative mean. Intraday FX momentum exists (see Part 4) but this implementation doesn't capture it.
FOREX Breakout Momentum	Kill	Negative mean, thin n, same folklore family.
FOREX forex_zscore_200d_fade	Kill — and it's fighting the known effect	Fading 200-day moves contradicts FX time-series momentum, which the literature finds works. Sign of a wrong prior, not bad luck.

Note the healthy pattern: FOREX losing money means your cost model isn't obviously flattering everything. That's worth preserving.

3. Optimizations — exact thresholds

Ranking/statistics

Replace cumulative PnL with per-trade mean t-statistic via block bootstrap (block = 1 trading day; trades cluster intraday).
Aggregate to daily portfolio returns per (class, strategy) bucket — one observation per day — since 27 trades/day makes trade-level n wildly overstated. Report n_days, not just n_trades.
Apply Deflated Sharpe Ratio (Bailey–López de Prado) with N_trials = 370, adjusted for correlation among strategies (effective trials probably 50–100). Alternatively White's Reality Check / Hansen SPA across the full bucket set in one test.
Entry bar to any ranking: n ≥ 100 trades AND ≥ 6 calendar months AND ≥ 2 distinct regimes (e.g., both up- and down-trend months for the underlying).

Gates v2 (concrete)

PROVEN (paper): OOS (post-lock) t ≥ 2.5, PF ≥ 1.3 at 2× modeled costs, max DD ≤ 25% at quarter-Kelly, ≥ 100 OOS trades.
WEAK: t 1.5–2.5 and PF ≥ 1.2 at 1× costs → keep tracking, no allocation.
KILL: PF < 1.0 at 2× costs, or OOS t < 0 over ≥ 50 trades, or no trades in 60 days (regime-dependent signal).
INSUFFICIENT: anything below n ≥ 100 / 6 months / 2 regimes — not ranked at all.

Sizing & portfolio

Quarter-Kelly: f = 0.25 × μ/σ² with per-trade risk cap 1% of bankroll; concurrency cap (e.g., max 5 open positions per class); equal risk contribution across surviving buckets; daily rebalancing of weights.
Benchmark every class; report alpha and information ratio vs. the benchmark, not raw PnL.

Costs & fills

Fills at next bar open ± half-spread; slippage = f(participation), participation capped at 1% of bar volume. Per-side costs: crypto 5–15 bps, equity/ETF 3–5 bps, FX 1–2 bps. All results reported at 1× and 2× costs.

Validation

Rolling walk-forward: rank on trailing 120 trading days, trade next 20, roll monthly — never a single split. Or combinatorial purged cross-validation (CPCV) with embargo of 1 day.
Pre-register rules and freeze parameters before the OOS window; if rules were iterated on this same ledger, the whole in-sample is contaminated and only post-lock data counts.

4. Research-backed alternatives (OHLCV-friendly)

Crypto

Strategy	Rule	Why it works	Paper
Cross-sectional crypto momentum	Rank coins by past 4-week return excluding the most recent week; long top quintile (long/short if borrow is cheap)	Underreaction/attention; weekly momentum documented as a priced crypto factor	Liu & Tsyvinski, "Risks and Returns of Cryptocurrency," Review of Financial Studies, 2021
Weekly short-term reversal	Long last week's biggest losers, short winners	Microstructure overreaction at weekly horizon in crypto specifically	Liu & Tsyvinski (2021); Lehmann, "Fads, Martingales, and Market Efficiency," QJE, 1990
Vol-managed time-series momentum	Long if trailing 12-1 month return > 0, else flat; scale exposure by σ_target/σ_realized (e.g., 15% target)	Trend persistence + variance timing raises Sharpe and kills crash exposure	Moskowitz, Ooi & Pedersen, "Time Series Momentum," JFE, 2012; Moreira & Muir, "Volatility-Managed Portfolios," JF, 2017

Equity

Strategy	Rule	Why	Paper
52-week high momentum	Buy stocks within 5% of their 52-week high; hold 3–12 months	Anchoring/disposition effect — investors underreact near highs	George & Hwang, "The 52-Week High and Momentum Investing," JF, 2004
10-month SMA tactical timing	Long index if price > 10-month SMA, else T-bills	Trend-following cuts drawdowns at negligible cost	Faber, "A Quantitative Approach to Tactical Asset Allocation," JWM, 2007; Hurst, Ooi & Pedersen, "A Century of Evidence on Trend-Following Investing," JPM, 2017
Vol-managed momentum	Scale a momentum portfolio inversely to trailing realized vol	Momentum has crash risk; vol-scaling removes it	Barroso & Santa-Clara, "Momentum Has Its Moments," JF, 2015

ETF

Strategy	Rule	Why	Paper
Cross-sectional relative strength (vol-weighted)	Rank sector/style ETFs by 12-month return minus last month; long top 3, vol-weighted; monthly rebalance	Momentum is pervasive across asset classes, including liquid ETFs	Asness, Moskowitz & Pedersen, "Value and Momentum Everywhere," JF, 2013
TSMOM on ETF underlyings with vol overlay	12-1 sign filter + 15% vol target per sleeve	Diversified trend has a century of evidence	Moskowitz et al. (2012); Hurst et al. (2017)

FX

Strategy	Rule	Why	Paper
FX carry, vol-targeted	Long high-yielding vs. low-yielding currencies (needs forward points/rate data; this is the one that needs non-OHLCV input)	Risk-premia + slow unwinding of funding shocks	Menkhoff, Sarno, Schmeling & Schrimpf, "Carry Trades and Global Foreign Exchange Volatility," JF, 2012
Cross-sectional currency momentum	Rank pairs by 1-month return, hold 1 month; long winners vs. short losers	Underreaction to macro news in FX	Menkhoff, Sarno, Schmeling & Schrimpf, "Currency Momentum Strategies," JFE, 2012; Okunev & White, "Do Momentum-Based Strategies Still Work in Foreign Currency Markets?," JFQA, 2003
Intraday momentum (replaces London breakout)	Go long if the first 30-min session return > 0, enter near 11:00 London, exit near NY close (or the documented first-half-hour → last-half-hour effect)	Order-flow imbalance persistence within the day — an actual documented intraday effect, unlike folklore "breakout of the Asian range"	Gao, Han, Li & Zhou, "Market Intraday Momentum," JFE, 2018 (documented in index futures; extensions to FX)

Context worth remembering: Brock–Lakonishok–LeBaron (1992) found technical rules "worked" pre-1986, but Sullivan–Timmermann–White (1999, JF) showed most of that evaporates under data-snooping correction. Your generic "scout" strategies sit exactly in the family with low prior odds — which is why the bar must be t ≥ 3, not t ≥ 1.

5. Cheapest out-of-sample kill test per class

Cheapest overall (do this first, it's free — uses the existing ledger):

Placebo permutation test, all classes: keep each bucket's exit rules and trade count, randomize entry timestamps within the same period, recompute mean; 10,000 draws. Kill any bucket whose real mean sits below the 95th percentile of its placebo distribution. Combined with one White Reality Check / SPA test over all 370 buckets, this costs nothing and eliminates most survivors.

Then per class:

CRYPTO — kill now. Between walk-forward −79.7% and t≈0.9, the cheapest test is the one already done. If you want one more: vol-matched alpha vs. spot BTC buy-and-hold over the same 309 days; kill if alpha ≤ 0. Futility threshold already met.
EQUITY — frozen-parameter forward run: lock the Donchian rule set today (pre-register exact parameters), trade 60 calendar days or 30 trades, kill if PF < 1.0 at 2× costs or max DD > 20%. This costs calendar time but zero overfitting risk. Free fallback: 12-fold CPCV on the existing ledger; kill if aggregate OOS t < 1.5.
ETF — 3-fold rolling walk-forward on existing data (free): re-rank monthly, train trailing 120 days, test next 20, three folds; kill if any fold PF < 1.0 or aggregate OOS t < 1.5. Current OOS (+16.5%, n=24) is suggestive but too small to certify.
FOREX — futility stop, no test. All three top strategies have negative means and PF ≤ 0.67. Spending more compute to confirm a negative is the wrong trade. Kill the class, reallocate the testing budget to EQUITY/ETF validation. If governance demands a test: pre-register one 30-trade forward window with kill-on-PF<1.0 — but the prior is already dead.

Bottom line: the ledger and the gates are honest; the simulation isn't. Nothing here is statistically distinguishable from the luck you'd get searching 370 buckets, the walk-forward confirms it in crypto, and the correct move is to shrink per-trade sizing to quarter-Kelly with concurrency caps, raise the promotion bar to t ≥ 3 / DSR > 0 / PF ≥ 1.3 at double costs, and replace folklore rules with the named, replicated effects above — cross-sectional momentum and vol-managed trend are where the prior evidence actually lives.