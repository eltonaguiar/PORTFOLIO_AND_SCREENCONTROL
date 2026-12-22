Bottom line: no selected strategy is proven; the only honest conclusion is “do not deploy.” Your own audit3 gates say 0 PROVEN / 0 CANDIDATE / 44 WEAK / 8 KILL, and the walk-forward table kills CRYPTO and EQUITY, leaves FOREX with zero OOS trades, and leaves ETF top-1 as the only positive OOS candidate — with n=24. The in-sample simulation table is a selection-biased artifact, not evidence.

Q1. METHODOLOGY ATTACK

In-sample selection and in-sample simulation are circular. You rank on the same period you simulate. This is the single most fatal flaw: the reported CAGR/Sharpe/DD are conditional on having already seen the winners. Evidence: the walk-forward flips CRYPTO top-1 from +53.68% to −79.66%, EQUITY top-1 from +96.86% to −1.43%, and MIX top-1 from +51.46% to −16.16%. Could flip? It already has. Cheapest test: delete the in-sample table entirely; report only the walk-forward or purged cross-validation.

Multiple testing is not corrected. You have ~36 eligible strategies across 4 classes, plus top-1/top-3 and “positive classes” choices. Ranking the maximum of 36 noisy strategy means produces a winner’s curse. Your audit3 result of 0 PROVEN is consistent with this. Could flip? Yes: the top crypto strategy is likely the maximum of 10 crypto means, not a true edge. Cheapest test: White Reality Check / Hansen SPA over all strategies, or Deflated Sharpe Ratio with the number of trials set to all variants tested, not just eligible ones . Threshold: SPA p<0.05; DSR>0.95.-
70
-
75

The ranking metric is inconsistent with the simulation metric. You rank by sum of simple net PnL%, but you simulate by compounding. Sum of simple returns rewards trade count and volatility, not compoundable edge. Example: CRYPTO top-1 has sum +81.06% but compounded only +53.68%; fixed-stake $1,000 is $1,810.56, higher than compounded $1,536.84. That is volatility drag, and your rank metric ignores it. Could flip? Yes: ranking by geometric mean per trade or CAGR could reorder top-1/top-3. Cheapest test: rank by geometric mean or by lower-bound compounded CAGR; if the ranking changes, the selection is not robust.

n≥30 is not an effective-sample-size gate. prediction_market_consensus has n=79 but only 8 calendar days of history (2026-12-14 to 2026-12-22). MomentumEMA has n=73 on one day. These are not 79 or 73 independent observations. Could flip? Yes: the crypto top-3 includes a strategy with no pre-October training history. Cheapest test: require n≥30 distinct entry dates and n≥30 distinct trading days, and for event-driven strategies require ≥20 independent events.

The strategy universe is not point-in-time; this is backfill and dead-strategy bias. prediction_market_consensus starts 2026-12-14, so it cannot be selected in a walk-forward with a 2026-10-01 cutoff. EQUITY top-3 Breakout Momentum stops trading on 2026-05-11, seven months before selection. FOREX top-3 forex_zscore_200d_fade starts 2026-12-06 and has no training history; FOREX top-2 Breakout Momentum stops 2026-05-11. This is look-ahead in strategy availability, not just overfitting. Could flip? Yes: excluding strategies with no pre-cutoff history or no recent trades changes the top-3 sets materially. Cheapest test: rebuild the eligible set at each selection date using only strategies with n≥30 before that date and at least 5 trades in the prior 3 months.

No benchmark or alpha. Long-only equity/ETF breakout strategies can be pure market beta. You never compare to buy-and-hold SPY, BTC, or an ETF momentum index. Could flip? Yes: EQUITY top-1 +96.86% may have a beta near 1 and zero alpha if the equity market rallied over 2026. Cheapest test: regress strategy daily returns on SPY/BTC/benchmark; require alpha>0 with t>2 and OOS alpha>0.

Closed-pick survivorship. You only use resolved closed picks. Open losing trades are excluded by construction; strategies that hold losers indefinitely look better. Could flip? Yes, upward bias. Cheapest test: count unresolved/open picks by strategy and age; include them at mark-to-market and compare.

Overlapping trades break the “100% invested, one at a time” bucket model. prediction_market_consensus has 79 trades in 8 days — likely ~10/day. If trades overlap, compounding them sequentially with 100% of capital double-counts the same capital and is not executable. Could flip? Yes: the simulation returns and drawdowns are invalid if max concurrency>1. Cheapest test: compute max concurrent open positions per bucket using entry and exit timestamps; require max concurrency=1, or split capital 1/k across concurrent trades.

Compounding at 100% per trade creates path-dependent fantasy. A single early loss changes the terminal wealth; fixed-stake and compounded results differ, as CRYPTO top-1 shows. You report both but select on neither. Could flip? Yes. Cheapest test: report per-trade mean with bootstrap CI and both fixed-stake and geometric-compounded results; do not rank by terminal wealth.

Sharpe is inflated by forward-filled daily marks and inconsistent annualization. You forward-fill zero returns on days with no closed marks, which reduces daily volatility and inflates Sharpe; then you annualize all classes by √365. Equities/ETFs/FX do not trade 365 days. Using √365 instead of √252 overstates those Sharpes by ~20% (√(365/252)=1.204). Could flip? Yes: ETF top-1 Sharpe 1.84 becomes ~1.53 on a 252-day basis. Cheapest test: recompute Sharpe on trading-day annualization and on per-trade returns; subtract the risk-free rate.

Drawdown is measured on closed-trade equity, not mark-to-market open positions. A trade that is deeply negative intrabar but recovers by close is not counted. The 82.7% CRYPTO max drawdown is already unacceptable; true intra-trade drawdown may be worse. Could flip? Yes, risk is understated. Cheapest test: mark open positions daily using OHLC; compute max DD using intraday low for longs and high for shorts.

Equal-weight buckets ignore correlation and volatility. MIX top-1 gives CRYPTO top-1 a 25% weight despite an 82.7% max DD; the mix max DD is 56.0%. That is not diversification. Pairwise correlations among breakout strategies are likely >0.7, so the effective number of buckets is less than 3. Could flip? Yes: risk-parity or inverse-vol weighting would materially change MIX. Cheapest test: compute the correlation matrix of daily bucket returns; require pairwise corr<0.7 and effective n≥3; otherwise merge buckets.

“Positive classes only” is post-hoc unless the filter is based on training data. The MIX top-1 positive-classes result (+70.37%) is better than all-eligible (+51.46%) mainly because it drops FOREX after seeing FOREX is negative. Could flip? Yes: this is a second layer of selection bias. Cheapest test: apply the positivity filter using only pre-October data; if FOREX is excluded and MIX top-1 OOS is still negative, the positive-classes table is not a valid strategy.

Top-1 is allowed to be negative. FOREX top-1 london-breakout-scout has mean −0.084%, PF 0.67, WR 39.1%; top-3 are all negative. Calling this “top-1” is meaningless. Could flip? Yes: requiring top-1 mean>0 would eliminate FOREX and change MIX. Cheapest test: top-1 must have a positive lower confidence bound; if none, class allocation = 0.

Cost model is too optimistic and incomplete. CRYPTO 9.97 bp round trip, EQUITY/ETF 5 bp, FX 2 bp. These may be institutional, but they omit crypto funding, equity borrow/short costs, FX rollover, taxes, dividends, market impact, and breakout slippage. Could flip? Yes for thin edges: ETF top-3 rsi-divergence-scout has mean 0.026%; doubling costs to 10 bp turns it negative. Cheapest test: double costs, add funding/borrow, enter at next-open + slippage; require positive after all three.

Data corruption is handled by an arbitrary drop rule. Dropping |net|>+50% or <−30% removes 21 rows, but 0.25% corrupted prices means the feed is unreliable; token splits/redenominations can masquerade as −99%. Could flip? The ranking is unchanged, but means/Sharpe can still shift. Cheapest test: cross-check prices against exchange OHLC; winsorize at 1st/99th percentile; recompute with raw vs cleaned and report both.

The “whole book compounded at 100% per trade” baseline is invalid. 8,436 overlapping picks cannot each be 100% of capital sequentially. The <$0.01 result is a mathematical artifact of compounding a negative mean many times, not evidence that selected strategies are good. Cheapest test: compare selected strategies to random-entry subsets of the same n and holding period, and to buy-and-hold benchmarks.

Walk-forward OOS is too short and single-regime. Only ~3 months (2026-10-01 to 2026-12-22). CRYPTO −79.66% is enough to kill, but ETF +16.46% with n=24 is not enough to promote. Could flip? ETF could be a 3-month fluke. Cheapest test: require ≥12 months OOS or ≥30 independent OOS trades before promotion.

No statistical significance on win rate, PF, or mean. CRYPTO top-1 WR 48.1% is not better than a coin flip; EQUITY top-1 WR 56.2% with n=48 has a 95% binomial CI of roughly 42–70%; ETF top-1 WR 55.8% with n=86 is marginal. PF has no confidence interval. Cheapest test: Wilson/binomial CI for WR; cluster-robust t-stat for mean; block-bootstrap CI for PF.

Q2. STRATEGY-BY-STRATEGY CRITIQUE

CRYPTO

momentum_breakout — likely overfit to a crypto bull regime. Known effect: time-series momentum / Donchian breakout is documented in futures, FX, and crypto . But this implementation has n=129, mean 0.628%, WR 48.1%, PF 1.18 — thin edge, high DD, and OOS −79.66%. Would convince me: n≥100 across at least 3 regimes (trend up/down/chop), cluster-robust t>3, DSR>0.95, OOS positive with n≥30, and positive after 2× costs. It currently fails every one.-
95

prediction_market_consensus — likely event-cluster overfit, not a known asset-pricing premium. Closest known effect is favorite-longshot bias in betting/prediction markets , but that is about odds calibration, not a crypto trading edge. n=79 in 8 days is not 79 independent observations; effective n may be 1–5 events. Would convince me: ≥20 independent events, cluster-level bootstrap, point-in-time eligibility, executable odds/liquidity, and OOS positive after costs. It has none.-
118
-
122

bb-squeeze-breakout-scout — likely overfit; volatility-contraction breakout is a practitioner pattern with thin academic support. n=33, mean 0.138%, PF 1.06 — barely above zero and indistinguishable from noise after multiple testing. Would convince me: n≥100, t>3, DSR>0.95, OOS positive, and benchmark alpha. Otherwise drop.

EQUITY

donchian-stock-breakout — plausible trend effect, but likely market beta plus one dominant trade. Known effect: Donchian breakout is a technical implementation of trend following . n=48, mean 1.767%, PF 1.65; best trade +37.44% is ~44% of the cumulative sum. OOS n=11, −1.43%. Would convince me: alpha vs SPY with t>2, n≥100, OOS n≥30 positive, and positive after dropping the best trade.

vol-contraction-scout — likely overfit; VCP is a practitioner pattern, not a robust documented premium. n=70, mean 0.803%, PF 1.40. No benchmark, no OOS evidence. Would convince me: OOS n≥30, alpha vs SPY, and positive in at least 2 volatility regimes. Currently unproven.

Breakout Momentum — overfit to an 8-week window and dead thereafter. Sample is 2026-03-19 to 2026-05-11 only; no OOS trades after May. A strategy that stopped trading seven months before selection should not be in the top-3. Would convince me: continuous trading through the OOS period, n≥100, and OOS positive. It has no live history.

ETF

rs-breakout-scout — the most plausible candidate; cross-sectional momentum is documented, but this is unproven. Known effect: relative-strength breakout is cross-sectional momentum . n=86, mean 0.593%, PF 1.62, WR 55.8%; OOS +16.46% with n=24, Sharpe 2.67. This is the only survivor. Would convince me: OOS n≥30, OOS t≥1.65, alpha vs an ETF momentum benchmark, and positive after 2× costs. It is a candidate, not a proven strategy.

adx-trend-scout — marginal trend-following beta; ADX is an indicator, not a premium. n=46, mean 0.273%, PF 1.45; OOS top-3 +3.25% with n=55. Would convince me: alpha vs SPY/ETF trend benchmark with t>2 and OOS n≥30. Without alpha, it is likely beta.

rsi-divergence-scout — likely noise; RSI divergence has weak and contradictory academic evidence. n=57, mean 0.026%, PF 1.02 — essentially zero. Including it in top-3 at 1/3 weight is not diversification; it is dilution. Would convince me: n≥100, t>3, OOS positive after costs. Otherwise drop.

FOREX

london-breakout-scout — no edge; kill. Known practitioner intraday session breakout, but not a documented robust premium. n=64, mean −0.084%, PF 0.67, WR 39.1%. The “top-1” is the least-negative strategy, not a winner. Would convince me: positive mean with t>2 and OOS n≥30. It has neither.

Breakout Momentum — negative, short-sample, dead after May; kill. FX momentum is a known effect , but this implementation has n=37, mean −0.457%, PF 0.40, and stops trading in May. It is overfit to one 8-week regime. Would convince me: continuous OOS trading, n≥60, positive mean after costs. It fails.

forex_zscore_200d_fade — catastrophic; kill. n=33, mean −0.703%, PF 0.07, WR 9.1%; no training history before December. This is a tail-risk artifact, not a mean-reversion edge. Would convince me: nothing at this sample size; discard.

Q3. OPTIMIZATIONS — EXACT STATISTICS AND THRESHOLDS

Ranking metric

Rank on a risk-adjusted, selection-corrected statistic, not cumulative PnL%. Use cluster-robust t-stat on mean net return, clustered by entry date and asset; require t>3.0 for in-sample selection (Harvey-Liu-Zhu multiple-testing hurdle) and t>1.65 for OOS promotion . Ranking by t-stat would not put a high-n/low-edge strategy above a higher-mean strategy.

Use Deflated Sharpe Ratio with the correct trial count. DSR must account for all strategy variants tested; set N≥36, ideally N=all 370 ledger strategies. Require DSR>0.95 . A strategy that only passes unadjusted Sharpe 1.84 with N=1 is not evidence.

Use PBO/CSCV. Combinatorially symmetric cross-validation with S=16 submatrices; require PBO<0.10 . Given the in-sample/OOS flip, PBO is likely high for CRYPTO and EQUITY.

Use White Reality Check or Hansen SPA over the full strategy set. Require SPA p<0.05 . This directly controls data snooping and is the cheapest defensible selection gate.-
70
-
75

Rank by the lower 95% confidence bound of mean net return, not the point estimate. Require lower bound >0. Use empirical-Bayes shrinkage toward the class mean to avoid the winner’s curse; rank by posterior mean lower bound. Threshold: lower bound >0 and DSR>0.95.

Require minimum effective n: 30 independent entry dates, 30 distinct trading days, 20 independent events for event-driven strategies, 6 months of history, and at least 5 trades in the prior 3 months. This alone removes prediction_market_consensus, MomentumEMA, forex_zscore_200d_fade, and the dead Breakout Momentum buckets.

Require positive after dropping the best trade and after 2× costs. A top-1 strategy whose edge disappears when one trade is removed is not a strategy; it is one trade. Threshold: mean>0 after best-trade removal and after doubling costs.

Simulation

Report only walk-forward or purged cross-validation; no in-sample performance table as evidence. Use rolling 6-month train / 3-month test with a 1-month embargo; require at least 12 months OOS or 30 independent OOS trades. Threshold: OOS mean>0, OOS t>1.65, OOS max DD<25%.

Use stationary block bootstrap for confidence intervals. Politis-Romano stationary bootstrap with mean block length 10 days, 10,000 resamples; report 95% CI for CAGR, Sharpe, and max DD . Require the lower 95% bound of mean return >0; do not promote on a point estimate.

Mark open positions daily using OHLC, not closed-trade marks. Max DD should use intraday low for long positions and intraday high for short positions; include spread and slippage. Threshold: max DD<25%; if closed-trade DD is 82.7%, true DD is likely worse, so CRYPTO is killed on risk alone.

Use trading-day annualization and excess returns. CRYPTO 365, EQUITY/ETF 252, FOREX 260; subtract the risk-free rate. Recompute Sharpe on per-trade returns and daily returns; require both >0.5 OOS. This removes the √365 inflation for non-crypto classes .-
88

Position-size by volatility and correlation, not equal weight. Target 10% annualized vol per strategy using trailing 60-day realized vol; cap any strategy at 20% and crypto at 25% of portfolio; use risk parity or inverse-vol across buckets. Require pairwise correlation<0.7 and effective n≥3; merge correlated buckets.

Model concurrency explicitly. If max concurrent positions in a bucket is k>1, allocate 1/k of the bucket to each trade; do not compound 100% sequentially. Require max concurrency=1 for a “one-at-a-time” claim; otherwise the simulation is leverage.

Double the cost model and add funding/borrow. Crypto: at least 20 bp round trip plus funding; equity/ETF: at least 10 bp plus borrow; FX: at least 5 bp plus rollover. Enter at next-open, not signal close, and add slippage = max(5 bp, 0.1×ATR). Threshold: positive mean after all frictions.

Benchmark every bucket. Compare to buy-and-hold SPY/BTC, an ETF momentum benchmark, and random-entry with the same n and holding period. Require alpha>0 with t>2 and OOS alpha>0. Without this, long-only breakout strategies are beta.

Stress-test regime dependence. Split by realized-vol tercile and trend regime; require positive mean in at least 2 of 3 regimes. CRYPTO top-1 likely fails because its OOS period is a different regime.

Q4. BETTER, RESEARCH-BACKED STRATEGIES

Time-series momentum (TSMOM), all classes. Rule: at each month-end, compute the 12-month return (or 12-minus-1) for each asset; long if positive, short if negative; position size = 40% annualized target vol / trailing 60-day realized vol, capped at 2×; rebalance monthly. Premium: documented across equity index, currency, commodity, and bond futures ; century-long evidence ; crypto momentum factor . Data: daily/monthly OHLCV and risk-free rate. For crypto, use 365-day annualization and 7-day returns.-
95

Cross-sectional momentum (XSMOM), equities/ETFs/crypto. Rule: rank the investable universe on 12-minus-1 month return; long the top decile/quintile, short the bottom; equal-weight within legs; monthly rebalance. Premium: Jegadeesh-Titman ; value and momentum everywhere ; crypto size and momentum factors . Data: point-in-time universe, delisting returns, OHLCV. This is closer to rs-breakout-scout but with a documented premium and a benchmark.-
95

FX carry. Rule: rank currencies by 1-month forward discount or policy-rate differential; long the top 3, short the bottom 3; monthly rebalance; vol-target. Premium: currency risk factors and carry ; carry and global FX volatility . Data: spot and forward rates, interest rates — not OHLCV alone. This is a real premium, unlike london-breakout-scout.

FX momentum. Rule: rank currencies by 12-month return; long top 3, short bottom 3; monthly rebalance. Premium: currency momentum strategies . Data: spot FX and forward points. Your FOREX top-3 is a broken implementation of this; the documented version requires a broad currency cross-section and proper carry-adjusted returns.

Volatility-managed overlay. Rule: scale exposure to any strategy by target vol / previous month’s realized variance; cap at 2×; monthly. Premium: volatility-managed portfolios increase Sharpe for market, value, momentum, profitability, and carry . Data: daily strategy returns. This is the cheapest fix for the 82.7% crypto drawdown: size down when vol rises.

52-week-high momentum, equities/ETFs. Rule: buy stocks whose current price is within 5% of the 52-week high; hold 1–6 months; equal-weight; monthly. Premium: the 52-week high explains much of momentum profits . Data: OHLCV and point-in-time universe. This is a cleaner equity momentum implementation than donchian-stock-breakout.

Crypto funding/basis carry — use with caution. Rule: when annualized perp funding is extreme positive and the perp trades at a premium to spot, short perp/long spot, delta-neutral; exit when funding normalizes. Premium: basis/carry logic is standard, but I am not confident of a canonical academic citation for crypto funding carry; treat the citation as uncertain. Data: spot/perp prices, funding rates, exchange borrow/lending rates. Do not present this as research-backed without a proper citation.

Q5. KILL RULES — CHEAPEST OOS TEST PER CLASS

Use the same cheapest test for all four classes: one-sided t-test of OOS mean net return, with cluster-robust standard errors. Pass only if n≥30, mean>0, and t≥1.65. If any condition fails, kill or do not promote.

CRYPTO top-1 momentum_breakout: OOS n=33, mean = −79.66%, max DD 81.5%, Sharpe −7.07. Fail → kill. The threshold is mean>0 and t≥1.65; observed is catastrophically negative. No further analysis needed.

EQUITY top-1 donchian-stock-breakout: OOS n=11, mean = −1.43%, Sharpe 0.07. Fail on both n<30 and mean<0 → kill. Even if the mean were positive, 11 trades cannot support promotion.

ETF top-1 rs-breakout-scout: OOS n=24, mean = +16.46%, Sharpe 2.67. Fail on n<30 → do not promote; treat as unproven. If you relax the n gate to 20 to keep it alive, you are lowering the bar after seeing the result — exactly the false-positive mechanism. The only defensible status is “candidate, not proven.”

FOREX top-1 london-breakout-scout: OOS n=0 after 2026-10-01, and in-sample mean = −0.084%. Fail on n=0 and mean<0 → kill. A strategy with zero OOS trades is not a strategy; it is a dead ledger entry.