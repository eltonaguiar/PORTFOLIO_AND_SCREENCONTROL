Here is a blunt, critical peer review of your methodology, strategy selection, and simulation.
Q1. METHODOLOGY ATTACK
Flaw 1: Ranking by Cumulative PnL% guarantees selection of overfit, high-variance noise. Cumulative PnL% heavily rewards strategies that got lucky with a few large winners or high leverage, not consistent edge. Your own Walk-Forward (WF) results prove this: Crypto Top-1 collapsed from +53% IS to -79% OOS. Test: Rank by t-statistic of mean trade return or Deflated Sharpe Ratio (DSR). Threshold: t-stat > 2.0 (p < 0.05) after multiple-testing correction.
Flaw 2: Invalid compounding assumption with potential trade overlap. The formula V <- V * (1 + pnl_net_pct/100) assumes 100% of capital is deployed sequentially with zero cash drag and zero concurrent open positions. If two trades are open simultaneously, this math double-counts capital and artificially inflates CAGR. Test: Calculate the maximum number of concurrent open trades. If >1, the simulation is mathematically invalid. Fix: Use margin-weighted returns or explicitly model a cash account.
Flaw 3: Sharpe Ratio calculated on sparse daily marks is artificially inflated. You calculate Sharpe on daily returns sqrt(365). If a strategy trades 48 times in 10 months, ~90% of daily returns are exactly 0%. This collapses the standard deviation denominator, creating a fake, inflated Sharpe. Test: Calculate Sharpe on per-trade returns, annualized by trade frequency: Sharpe_trade = (mean_trade_return / std_trade_return) * sqrt(trades_per_year).
Flaw 4: Massive multiple testing / data snooping bias. You filtered down to strategies with n >= 30, but the audit notes "318 INSUFFICIENT_N". This means you tested ~350+ strategies and only reported the ones that passed the n>=30 and "top PnL" gate. This is classic p-hacking. Test: Apply Holm-Bonferroni correction or False Discovery Rate (FDR) to the p-values of all 350+ strategy mean returns.
Flaw 5: "Top-1" selection in losing asset classes is a logical fallacy. FOREX Top-1 (london-breakout-scout) has a -5.28% return and 0.67 PF. You selected it simply because it was the "least bad" among strategies with n>=30. Selecting a structurally losing strategy because it cleared a minimum sample size threshold is a severe methodological error. Test: Implement a hard gate: Profit Factor >= 1.1 and Mean Return > 0 before any ranking occurs.
Flaw 6: Fragile, static cost model. A flat 9.97 bp for Crypto ignores slippage on breakouts and perpetual funding rates (which can easily exceed 50-100 bp/day during volatility). A flat 5 bp for Equity ignores the wider spreads on the penny stocks your ledger clearly trades (e.g., penny_stock_picks with -975% return). Test: Run a cost sensitivity analysis at 2x and 3x the assumed basis points.
Q2. STRATEGY-BY-STRATEGY CRITIQUE
CRYPTO #1: momentum_breakout. Known effect: Yes, momentum/breakout. Critique: Plausible in crypto, but highly regime-dependent. The 48.1% WR is suspicious for a pure breakout (which typically has WR < 40% but high R:R). Likely overfit to a specific 2026 volatile regime. Evidence needed: OOS test in a low-volatility, sideways regime (e.g., 2022-2023 data) showing PF > 1.1.
CRYPTO #2: prediction_market_consensus. Critique: Extreme red flag. 79 trades between 2026-12-14 and 2026-12-22 is ~10 trades per day over an 8-day window. This is a micro-sample artifact, look-ahead bias, or a data feed glitch. It is statistically meaningless. Evidence needed: Minimum 6 months of continuous out-of-sample data.
CRYPTO #3: bb-squeeze-breakout-scout. Known effect: Volatility expansion (John Carter's Squeeze). Critique: n=33 is barely above your 30-trade gate. It is highly susceptible to noise and survivorship bias.
EQUITY #1: donchian-stock-breakout. Known effect: Turtle Traders / Donchian Channel. Critique: A 56.2% Win Rate for a Donchian breakout is abnormally high. This strongly suggests curve-fitting the lookback period (e.g., testing 10, 20, 50 days and picking the best) to 2026 equity trends. Evidence needed: Parameter stability test (e.g., does it work at 15-day and 25-day lookbacks, or only exactly 20?).
EQUITY #2: vol-contraction-scout. Known effect: VCP (Volatility Contraction Pattern, Minervini). Critique: Plausible edge, but requires strict volume confirmation. Verify if volume is actually in the model or just the name.
EQUITY #3: Breakout Momentum. Critique: Micro-sample overfit. 38 trades between 2026-03-19 and 2026-05-11 (less than 2 months). This is a spring seasonal artifact, not a strategy.
ETF #1: rs-breakout-scout. Known effect: Relative Strength breakout (Mansfield / O'Neil). Critique: Most plausible of the bunch. n=86 is adequate, and ETFs have lower idiosyncratic risk than individual equities, making RS more robust.
ETF #2: adx-trend-scout. Known effect: ADX trend following (Welles Wilder). Critique: ADX is a lagging indicator. In choppy markets, it generates whipsaws. PF of 1.45 is acceptable, but needs regime conditioning.
ETF #3: rsi-divergence-scout. Critique: RSI divergence is notoriously noisy, subjective, and difficult to quantify robustly without curve-fitting the exact swing points. n=57, WR 40.4%, PF 1.02 is barely above random noise.
FOREX #1, #2, #3. Critique: All three are structurally losing strategies (negative sum, PF < 1.0). forex_zscore_200d_fade has a 9.1% win rate. They were only "selected" because of the flawed n>=30 rule applied to a failing asset class. They should be discarded entirely.
Q3. OPTIMIZATIONS
Ranking Metric: Replace Cumulative PnL% with Deflated Sharpe Ratio (DSR) (Bailey, Lopez de Prado, 2015). DSR penalizes strategies for high skewness, high kurtosis, and the number of trials. Threshold: DSR > 0 (indicates the Sharpe is statistically significant after multiple testing adjustments).
Multiple Testing Control: Apply the False Discovery Rate (FDR) (Benjamini-Hochberg procedure) to the p-values of the mean trade returns across all strategies tested in a class. Threshold: Adjusted p-value < 0.05.
Simulation Fix: Implement Block Bootstrap (e.g., Stationary Bootstrap with mean block length of 20 trades) to generate 95% confidence intervals for CAGR and Max DD. If the lower bound of the 95% CI for CAGR is < 0, the strategy is not robust.
Position Sizing: Replace equal-weighting across buckets with Volatility Targeting (size each strategy to contribute equal ex-ante volatility, e.g., 10% annualized vol) or Fractional Kelly (e.g., Half-Kelly based on historical WR and payoff ratio).
Cost Model: Add a dynamic slippage buffer. For breakouts, assume slippage is 2x the normal spread. Test: Re-run the top 3 strategies with a 50% and 100% increase in the assumed transaction cost. If PF drops below 1.0, the edge is illusory.
Minimum Sample Size: Raise the gate from n >= 30 to n >= 100 trades, OR require a minimum time duration of 12 months to survive multiple market regimes.
Q4. BETTER STRATEGIES
CRYPTO: Cash-and-Carry / Funding Rate Arbitrage
Rule: Long spot asset, short perpetual futures of the same asset when the annualized funding rate is > 15%. Hold until funding normalizes or contract expiry.
Why it works: Structural, persistent demand for leveraged long exposure in crypto markets creates a predictable premium paid by longs to shorts.
Canonical Reference: "The Cryptocurrency Futures Basis" (e.g., Kolb et al., or standard crypto market microstructure literature).
Data needed: Spot OHLCV, Perpetual Futures OHLCV, and historical funding rate timestamps.
EQUITY: Quality Minus Junk (QMJ)
Rule: Long stocks in the top quintile of a quality score (high profitability, low debt, stable earnings growth), short stocks in the bottom quintile. Rebalance monthly.
Why it works: Investors systematically overpay for "lottery-like" junk stocks and underprice safe, high-quality compounders.
Canonical Reference: Asness, Frazzini, and Pedersen (2018), "Quality Minus Junk".
Data needed: Monthly fundamental data (ROE, debt-to-equity, earnings variability) + price data.
ETF: Time-Series Momentum (Trend Following)
Rule: Go long an ETF if its 12-month (or 9-month) trailing return is positive; go short (or to cash) if negative. Rebalance monthly.
Why it works: Behavioral underreaction to macroeconomic trends and the hedging demands of managed money.
Canonical Reference: Moskowitz, Ooi, and Pedersen (2012), "Time Series Momentum".
Data needed: Daily or monthly ETF adjusted close prices.
FOREX: FX Carry Trade
Rule: Go long the currency with the highest central bank interest rate, short the currency with the lowest, rebalanced monthly.
Why it works: Compensation for bearing global downside macroeconomic risk (the "crash risk" premium).
Canonical Reference: Lustig, Roussanov, and Verdelhan (2011), "Common Risk Factors in Currency Markets".
Data needed: Historical central bank policy rates or 3-month sovereign bill yields for G10 currencies.
Q5. KILL RULES
For each evaluable class, here is the single cheapest, most definitive out-of-sample test to kill the Top-1 strategy.
CRYPTO (momentum_breakout): Regime Shift OOS Test. Train on 2026 H1 (low/medium vol), test on 2026 H2 (or vice versa). Pass Threshold: OOS Profit Factor > 1.1 AND OOS Win Rate is within ±10% of the In-Sample Win Rate. (Your current WF result of -79% return and -7.07 Sharpe already fails this catastrophically).
EQUITY (donchian-stock-breakout): Transaction Cost Stress Test. Re-simulate the IS period with all transaction costs (commission + estimated slippage) multiplied by 2.5x (e.g., from 5 bp to 12.5 bp). Pass Threshold: Net Cumulative Return remains > 0 and Profit Factor > 1.15. Breakouts are highly sensitive to slippage; if it fails, the edge is consumed by friction.
ETF (rs-breakout-scout): Deflated Sharpe Ratio (DSR) Gate. Calculate the DSR accounting for the total number of ETF strategies tested (at least 6, plus the 318 insufficient_N). Pass Threshold: DSR > 0. If DSR < 0, the observed Sharpe of 1.84 is a statistical illusion driven by multiple testing, and the strategy must be killed.
FOREX (london-breakout-scout): Absolute Profitability Gate. Since the entire class is structurally negative in your ledger, the rule is: In-Sample Profit Factor < 1.0 OR Mean Trade Return < 0. Pass Threshold: None. The strategy is already dead; do not allocate capital to the "least bad" losing strategy.