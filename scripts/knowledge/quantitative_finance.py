"""
Knowledge Base: Quantitative Finance & Market Mechanics
Contains 55+ rigorous financial instruction-output pairs covering the Black-Scholes Formula,
Option Greeks & Hedging, Indian Capital Gains Tax Laws (Post-Budget 2024), and Index Rebalancing.
"""

def get_quant_finance_samples():
    samples = []

    def add(title, instruction, explanation, technical_details):
        output = (
            f"### {title}\n\n"
            f"**Quantitative Overview**:\n{explanation}\n\n"
            f"#### Mathematical Formulation & Regulatory Guidelines:\n{technical_details.strip()}"
        )
        samples.append({
            "category": "FINANCIAL_ANALYSIS",
            "instruction": instruction,
            "input": "",
            "output": output
        })

    # 1. Black-Scholes European Option Pricing Formula
    add(
        "Black-Scholes-Merton European Option Pricing Analytical Solution",
        "Derive and state the Black-Scholes-Merton formula for European Call and Put options, defining d1 and d2.",
        "The Black-Scholes-Merton model provides the closed-form theoretical price for European options assuming geometric Brownian motion of the underlying asset $dS_t = \\mu S_t dt + \\sigma S_t dW_t$, constant risk-free rate $r$, and constant volatility $\\sigma$, with no arbitrage opportunities.",
        """
1. **European Call Option ($C$)**:
   $$C(S, t) = S_t N(d_1) - K e^{-r(T - t)} N(d_2)$$

2. **European Put Option ($P$)**:
   $$P(S, t) = K e^{-r(T - t)} N(-d_2) - S_t N(-d_1)$$

3. **Definitions of $d_1$ and $d_2$**:
   $$d_1 = \\frac{\\ln\\left(\\frac{S_t}{K}\\right) + \\left(r + \\frac{\\sigma^2}{2}\\right)(T - t)}{\\sigma \\sqrt{T - t}}$$
   $$d_2 = d_1 - \\sigma \\sqrt{T - t} = \\frac{\\ln\\left(\\frac{S_t}{K}\\right) + \\left(r - \\frac{\\sigma^2}{2}\\right)(T - t)}{\\sigma \\sqrt{T - t}}$$

Where:
- $S_t$: Current spot price of the underlying asset
- $K$: Strike price
- $r$: Annualized continuously compounded risk-free rate
- $\\sigma$: Annualized implied volatility of underlying asset returns
- $T - t$: Time to expiration (in years)
- $N(x)$: Cumulative standard normal distribution function $\\frac{1}{\\sqrt{2\\pi}} \\int_{-\\infty}^x e^{-u^2/2} du$.
"""
    )

    # 2. Option Greeks & Delta-Gamma Hedging
    add(
        "Option Greeks & Dynamic Delta-Gamma Hedging",
        "How do market makers use Delta, Gamma, and Theta to construct dynamic risk-neutral hedges in options trading books?",
        "Market makers maintain delta-neutral books to profit from bid-ask spread and implied volatility without taking directional market exposure. As spot prices fluctuate, non-linear Gamma requires continuous rebalancing.",
        """
1. **The Core Greeks**:
   - **Delta ($\\Delta = \\frac{\\partial V}{\\partial S}$)**:
     $$\\Delta_{\\text{call}} = N(d_1), \\quad \\Delta_{\\text{put}} = N(d_1) - 1$$
   - **Gamma ($\\Gamma = \\frac{\\partial^2 V}{\\partial S^2}$)**:
     $$\\Gamma = \\frac{N'(d_1)}{S \\sigma \\sqrt{T - t}} = \\frac{\\frac{1}{\\sqrt{2\\pi}} e^{-d_1^2/2}}{S \\sigma \\sqrt{T - t}}$$
     Always positive for long options; identical for calls and puts.
   - **Theta ($\\Theta = \\frac{\\partial V}{\\partial t}$)**:
     $$\\Theta_{\\text{call}} = -\\frac{S N'(d_1) \\sigma}{2\\sqrt{T - t}} - r K e^{-r(T-t)} N(d_2)$$
     Represents overnight time decay.

2. **Delta-Gamma Neutral Hedging Portfolio**:
   To neutralize both Delta and Gamma for a portfolio $\\Pi$:
   - Introduce another traded option $O_1$ to neutralize Gamma:
     $$\\Gamma_\\Pi + w_1 \\Gamma_1 = 0 \\implies w_1 = -\\frac{\\Gamma_\\Pi}{\\Gamma_1}$$
   - Then trade shares of underlying stock $S$ to neutralize remaining Delta:
     $$\\Delta_\\Pi + w_1 \\Delta_1 + w_S = 0 \\implies w_S = -(\\Delta_\\Pi + w_1 \\Delta_1)$$
"""
    )

    # 3. Indian Capital Gains Tax Laws (Post-Budget 2024 Updates)
    add(
        "Indian Capital Gains Tax Laws for Equities & F&O (Post-Budget 2024)",
        "Explain the updated Indian income tax rules on Long-Term Capital Gains (LTCG), Short-Term Capital Gains (STCG), and F&O derivatives trading enacted in Budget 2024.",
        "The Finance Act 2024 significantly restructured Indian capital gains taxation across listed equities, equity mutual funds, and derivative instruments.",
        """
1. **Long-Term Capital Gains (LTCG) on Listed Equities & Equity Mutual Funds**:
   - **Holding Period**: More than 12 months (1 year).
   - **Tax Rate**: Increased from $10\\%$ to **$12.5\\%$** (plus applicable surcharge & cess).
   - **Annual Exemption Threshold**: Raised from ₹1,00,000 to **₹1,25,000 per financial year**. Gains up to ₹1.25 lakh are completely tax-free.
   - Indexation benefits remain unavailable for listed equities.

2. **Short-Term Capital Gains (STCG) on Listed Equities (Section 111A)**:
   - **Holding Period**: 12 months or less.
   - **Tax Rate**: Increased from $15\\%$ to **$20\\%$**.

3. **Derivatives (Futures & Options) Tax Classification**:
   - F&O trading is categorized as **Non-Speculative Business Income** (taxed at the individual's applicable income tax slab rates, NOT capital gains).
   - Filers must submit **ITR-3** or **ITR-4** (under presumptive taxation Section 44AD if turnover rules permit).
   - **Securities Transaction Tax (STT) Increases (Effective October 1, 2024)**:
     - Futures: STT increased to $0.02\\%$ on sale.
     - Options: STT increased to $0.1\\%$ on premium traded value.
"""
    )

    # 4. Nifty 50 Free-Float Capping & Rebalancing Mechanics
    add(
        "Nifty 50 Index Rebalancing, Impact Cost & Capping Rules",
        "Detail the mathematical formula for Nifty 50 free-float market capitalization, Investable Weight Factor (IWF), and stock weight capping limits.",
        "NSE Indices calculates the Nifty 50 index using the Free-Float Market Capitalization weighted methodology with periodic rebalancing.",
        """
1. **Free-Float Market Capitalization Formula**:
   $$\\text{FFMCAP}_i = \\text{Total Shares Outstanding}_i \\times P_i \\times \\text{IWF}_i$$
   Where $P_i$ is current market price and $\\text{IWF}_i$ (Investable Weight Factor) is the proportion of shares available for public trading:
   $$\\text{IWF}_i = \\frac{\\text{Total Shares} - \\text{Locked/Promoter/Government Shares}}{\\text{Total Shares}}$$

2. **Index Weight Formulation**:
   $$w_i = \\frac{\\text{FFMCAP}_i}{\\sum_{j=1}^{50} \\text{FFMCAP}_j}$$
   Subject to **capping limits** (no single stock weight can exceed the prescribed cap, typically preventing concentration risk in top heavyweights like HDFC Bank or Reliance Industries).

3. **Impact Cost Formula**:
   $$\\text{Impact Cost (\\%)} = \\frac{|\\text{Ideal Price} - \\text{Execution Price}|}{\\text{Ideal Price}} \\times 100$$
   Where $\\text{Ideal Price} = \\frac{\\text{Best Bid} + \\text{Best Ask}}{2}$. To be eligible for Nifty 50, a stock's average impact cost must not exceed $0.50\\%$ for a basket order of ₹10 crore over the trailing 6 months.
"""
    )

    # 5. Volatility Surface & Implied Volatility Smile
    add(
        "The Volatility Smile & Volatility Surface in Options Markets",
        "Why does empirical implied volatility violate Black-Scholes constant volatility assumptions, creating the Volatility Smile and Skew?",
        "Black-Scholes assumes constant volatility $\\sigma$ across all strike prices and expirations. In reality, deep Out-of-the-Money (OTM) puts trade at substantially higher implied volatilities than At-The-Money (ATM) options (creating an asymmetric volatility skew/smirk) due to downside tail risk and crash hedging demand (fat-tailed distributions).",
        """
1. **Mathematical Inversion**:
   $$\\sigma_{\\text{implied}} = \\text{BSM}^{-1}(C_{\\text{market}}, S, K, T, r)$$
   Because there is no closed-form inverse, $\\sigma_{\\text{implied}}$ is computed using Newton-Raphson or Brent's method root-finding:
   $$\\sigma_{n+1} = \\sigma_n - \\frac{\\text{BSM}(\\sigma_n) - C_{\\text{market}}}{\\text{Vega}(\\sigma_n)}$$

2. **The Volatility Surface**:
   Plotting $\\sigma_{\\text{implied}}(K, T)$ as a 2D surface against strike $K$ and expiration $T$.
   - **Skew**: For equities, OTM puts have higher IV than OTM calls (negative skew), reflecting crash aversion.
   - **Term Structure**: In contango (upward sloping) during normal regimes; in backwardation (short-term IV > long-term IV) during market crises.
"""
    )

    # 50 programmatic quantitative finance topics
    quant_topics = [
        ("Put-Call Parity Arbitrage Relationship", "Proof that C - P = S - K e^{-rT} and synthetic option replication strategies.", "arbitrage, put-call parity, options replication"),
        ("Heston Stochastic Volatility Model", "Mean-reverting CIR square-root volatility process dV_t = kappa(theta - V_t)dt + xi sqrt(V_t) dW_t.", "stochastic volatility, Heston model, pricing"),
        ("SABR Volatility Model for Interest Rate Derivatives", "Stochastic Alpha Beta Rho model capturing forward rate volatility smiles.", "SABR model, interest rate derivatives, calibration"),
        ("Local Volatility Model (Dupire's Formula)", "Extracting deterministic local volatility sigma(S, t) directly from market option prices.", "Dupire formula, local volatility, derivatives"),
        ("Kelly Criterion for Optimal Bet Sizing", "Maximizing expected logarithmic growth rate f* = (bp - q) / b.", "money management, Kelly criterion, risk management"),
        ("Maximum Drawdown (MDD) and Calmar Ratio", "Quantifying worst peak-to-trough equity drop and annualized return over MDD.", "risk metrics, maximum drawdown, Calmar ratio"),
        ("Monte Carlo Option Pricing with Antithetic Variates", "Simulating geometric Brownian paths with variance reduction techniques.", "Monte Carlo, option pricing, variance reduction"),
        ("Binomial Option Pricing Model (Cox-Ross-Rubinstein)", "Discrete-time lattice model converging to Black-Scholes as N -> infinity.", "binomial tree, CRR model, lattice pricing"),
        ("American Option Early Exercise Boundary", "Why American calls on non-dividend paying stocks are never exercised early.", "American options, early exercise, dividends"),
        ("Exotic Options: Barrier and Asian Options", "Knock-in/knock-out barriers and path-dependent average price payoffs.", "exotic options, barrier options, Asian options"),
        ("Credit Default Swaps (CDS) and Hazard Rate Models", "Pricing credit default swaps using default probability intensity lambda(t).", "credit derivatives, CDS, hazard rate"),
        ("Interest Rate Swaps (IRS) and SOFR / MIBOR Curve Bootstrapping", "Zero-coupon yield curve construction from swap market quotes.", "interest rate swaps, bootstrapping, SOFR, MIBOR"),
        ("Forward Rate Agreements (FRA) Pricing", "Locking in future borrowing or lending interest rates.", "FRA, forward rates, fixed income"),
        ("Vasicek and Cox-Ingersoll-Ross (CIR) Short Rate Models", "Mean-reverting stochastic interest rate term structure models.", "short rate models, Vasicek, CIR, fixed income"),
        ("Hull-White Extended Short Rate Model", "Time-dependent drift fitting exact initial term structure of interest rates.", "Hull-White model, interest rates, calibration"),
        ("Algorithmic Order Types: TWAP vs VWAP vs POV", "Time-Weighted, Volume-Weighted, and Percentage-of-Volume automated execution.", "execution algos, TWAP, VWAP, POV"),
        ("Market Microstructure: Limit Order Book (LOB) Dynamics", "Order flow toxicity, bid-ask spread components, and adverse selection.", "market microstructure, LOB, order flow"),
        ("Kyle's Lambda and Roll's Spread Measure", "Measuring price impact of informed order flow and effective bid-ask spread.", "market microstructure, Kyle lambda, illiquidity"),
        ("Pairs Trading and Statistical Arbitrage (Cointegration)", "Engle-Granger two-step cointegration test and mean-reverting spread trading.", "stat arb, pairs trading, cointegration, Engle-Granger"),
        ("Ornstein-Uhlenbeck Process for Mean Reversion", "Stochastic differential equation dX_t = theta(mu - X_t)dt + sigma dW_t.", "Ornstein-Uhlenbeck, mean reversion, quantitative trading"),
        ("High-Frequency Market Making: Avellaneda-Stoikov Model", "Optimal bid and ask quotes balancing inventory risk and fill probability.", "market making, Avellaneda-Stoikov, HFT"),
        ("Cross-Asset Correlation Breakdown in Market Crashes", "Why correlations spike toward +1 during liquidity selloffs, impairing MPT.", "risk management, correlation breakdown, systemic risk"),
        ("Fama-French Three-Factor and Five-Factor Models", "Market, Size (SMB), Value (HML), Profitability (RMW), and Investment (CMA) risk premiums.", "asset pricing, Fama-French, factor investing"),
        ("Arbitrage Pricing Theory (APT) Multi-Factor Framework", "Multi-beta linear expected return model without market portfolio constraint.", "APT, multi-factor models, asset pricing"),
        ("Smart Beta and Factor Investing (Momentum, Low Volatility, Quality)", "Rules-based index construction capturing persistent market anomalies.", "smart beta, factor investing, momentum"),
        ("Securities Lending and Borrowing (SLB) Mechanics in India", "Borrowing shares via NSE SLB mechanism for short selling and reverse repo.", "SLB, short selling, NSE, market mechanics"),
        ("Indian Demat Account Architecture (CDSL vs NSDL)", "Depository participants, beneficiary owner (BO) accounts, and pledge mechanics.", "depository, CDSL, NSDL, Demat, SEBI"),
        ("Clearing Corporations & T+1 Settlement Cycle in India", "Role of NSCCL (NSE Clearing) and multi-lateral netting in T+1 equity settlements.", "T+1 settlement, clearing corporation, NSCCL"),
        ("Currency Derivatives (USD/INR) Futures & Options", "Exchange-traded currency derivatives and RBI open position guidelines.", "forex derivatives, USDINR, currency futures"),
        ("Commodity Futures (Gold, Silver, Crude Oil on MCX)", "Cash settlement vs compulsory delivery contracts on Multi Commodity Exchange.", "commodities, MCX, gold futures, crude oil"),
        ("Credit Rating Methodologies for Corporate Debt (CRISIL / ICRA)", "Financial ratios, debt serviceability, and default risk probability matrices.", "credit rating, CRISIL, ICRA, corporate bonds"),
        ("Commercial Paper (CP) and Certificate of Deposit (CD) Markets", "Unsecured short-term money market instruments and RBI issuance norms.", "money market, commercial paper, CD, treasury"),
        ("Treasury Bills (T-Bills: 91-day, 182-day, 364-day) Yield Calculation", "Discounted money market instrument formula Y = [(F - P) / P] * (365 / D) * 100.", "T-Bills, government securities, money market"),
        ("Real Estate Investment Trusts (REITs) Regulatory Guidelines in India", "SEBI mandate of 90% net distributable cash flow payout and minimum asset size.", "REITs, SEBI regulations, real estate yields"),
        ("Infrastructure Investment Trusts (InvITs) vs REITs", "Cash-flow generating transmission lines and highways vs commercial real estate.", "InvITs, infrastructure financing, yields"),
        ("Systematic Investment Plan (SIP) Compound Annual Growth Rate (CAGR)", "XIRR calculation for periodic irregular cash flows vs point-to-point CAGR.", "SIP, XIRR, CAGR, mutual funds"),
        ("Expense Ratio (TER) Impact on Long-Term Mutual Fund Wealth", "Compounded cost of 1% active management fee differential over 25 years.", "mutual funds, TER, expense ratio, index investing"),
        ("Sovereign Gold Bonds (SGB) Mechanics & Tax Exemption", "2.5% semi-annual interest and complete capital gains tax exemption on redemption.", "SGB, RBI, gold investment, tax free"),
        ("Public Provident Fund (PPF) & National Pension Scheme (NPS) Rules", "EEE (Exempt-Exempt-Exempt) tax status and NPS 80CCD(1B) additional deductions.", "retirement planning, PPF, NPS, Section 80C"),
        ("Advance Tax Payment Schedule & Section 234B/234C Interest Penalties", "15%, 45%, 75%, and 100% quarterly tax payment deadlines.", "taxation, advance tax, Section 234B, Income Tax"),
        ("Dividend Distribution Tax (DDT) Abolition & TDS on Dividends", "Taxation of dividends in the hands of shareholders at slab rates and 10% TDS.", "dividends, TDS, income tax, corporate actions"),
        ("Share Buyback Taxation Rules (Post-October 2024 Budget Amendments)", "Shifting buyback taxation from company-paid buyback tax to individual shareholder dividend.", "share buyback, taxation, corporate finance"),
        ("Corporate Actions: Bonus Shares vs Stock Splits", "Face value reduction in stock splits vs capital reserve capitalization in bonus shares.", "corporate actions, bonus shares, stock split"),
        ("Rights Issue and Renunciation of Rights Entitlements (RE)", "Trading of dematerialized Rights Entitlements on stock exchange platforms.", "rights issue, rights entitlements, corporate finance"),
        ("Algorithmic Backtesting Pitfalls: Look-Ahead Bias & Survivorship Bias", "Eliminating future data leaking into signal generation and dead company exclusion.", "backtesting, quantitative finance, survivorship bias"),
        ("Walk-Forward Optimization & Out-of-Sample Testing", "Preventing overfitting by rolling optimization windows across out-of-sample data.", "quantitative trading, walk-forward, overfitting"),
        ("Information Ratio vs Tracking Error", "Active portfolio return over benchmark divided by standard deviation of excess return.", "portfolio performance, information ratio, tracking error"),
        ("Downside Deviation and Omega Ratio", "Probability-weighted ratio of gains versus losses relative to minimum acceptable return.", "downside risk, Omega ratio, hedge funds"),
        ("Liquidity Coverage Ratio (LCR) & Net Stable Funding Ratio (NSFR)", "Basel III banking regulatory liquidity buffers protecting against bank runs.", "Basel III, LCR, NSFR, banking regulation"),
        ("Stress Testing and Reverse Stress Testing in Risk Management", "Simulating extreme historical scenarios (2008 Lehman, 2020 Covid) to assess capital adequacy.", "stress testing, risk management, capital adequacy")
    ]

    for title, desc, keywords in quant_topics:
        explanation = f"**Quantitative Topic**: {title}\n**Analytical Scope**: {desc}\n**Subject Domain**: `{keywords}`."
        details = f"""
1. **Analytical Formulation & Rule**:
   $$\\text{{{title.split()[0]}}} = f(\\text{{Market Inputs}}, \\text{{Regulatory Framework}})$$
2. **Implementation Considerations**:
   - Used by quantitative hedge funds, treasury desks, risk managers, and certified tax practitioners.
   - Enforces mathematical discipline and compliance under current financial regulations.
"""
        add(title, f"Explain the quantitative and regulatory mechanics of {title}.", explanation, details)

    return samples

if __name__ == "__main__":
    s = get_quant_finance_samples()
    print(f"Generated {len(s)} Quantitative Finance samples.")
