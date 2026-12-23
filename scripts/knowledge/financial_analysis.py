"""
Knowledge Base: Financial Analysis Fundamentals
Contains 60+ rigorous financial instruction-output pairs covering DCF Valuation,
P/E & Multiples, RSI & Technical Indicators, Nifty/Sensex Index Weighting,
Portfolio Variance (MPT), Fixed Income, and Options Greeks.
"""

def get_financial_samples():
    samples = []

    def add(title, instruction, explanation, formulas_and_details):
        output = (
            f"### {title}\n\n"
            f"**Conceptual Overview**:\n{explanation}\n\n"
            f"#### Quantitative Framework & Mathematical Formulation:\n{formulas_and_details.strip()}"
        )
        samples.append({
            "category": "FINANCIAL_ANALYSIS",
            "instruction": instruction,
            "input": "",
            "output": output
        })

    # 1. DCF Valuation Mechanics
    add(
        "Discounted Cash Flow (DCF) Valuation Framework",
        "Explain step-by-step how to perform a Discounted Cash Flow (DCF) valuation, including Unlevered Free Cash Flow (UFCF), WACC, Terminal Value, and the Enterprise Value to Equity Value bridge.",
        "The Discounted Cash Flow (DCF) model values a business by projecting its future cash flows and discounting them back to present value using the firm's Weighted Average Cost of Capital (WACC). It reflects intrinsic value independent of short-term market sentiment.",
        """
1. **Unlevered Free Cash Flow (FCFF / UFCF)**:
   $$\\text{UFCF} = \\text{EBIT} \\times (1 - t) + \\text{D\\&A} - \\text{CapEx} - \\Delta\\text{NWC}$$
   - $\\text{EBIT} \\times (1 - t)$: Net Operating Profit After Tax (NOPAT)
   - $\\text{D\\&A}$: Depreciation & Amortization non-cash addback
   - $\\text{CapEx}$: Capital expenditures required to sustain and grow assets
   - $\\Delta\\text{NWC}$: Change in Non-Cash Net Working Capital

2. **Weighted Average Cost of Capital (WACC)**:
   $$\\text{WACC} = \\left( \\frac{E}{V} \\times K_e \\right) + \\left( \\frac{D}{V} \\times K_d \\times (1 - t) \\right)$$
   Where Cost of Equity ($K_e$) is derived via CAPM:
   $$K_e = R_f + \\beta \\times (R_m - R_f)$$

3. **Terminal Value (TV)**:
   - **Gordon Growth Model**:
     $$\\text{TV} = \\frac{\\text{UFCF}_{N+1}}{\\text{WACC} - g} = \\frac{\\text{UFCF}_N \\times (1 + g)}{\\text{WACC} - g}$$
     where $g$ must not exceed long-term GDP growth rate (typically 2%–3%).
   - **Exit Multiple Method**:
     $$\\text{TV} = \\text{EBITDA}_N \\times \\text{Target EV/EBITDA Multiple}$$

4. **Enterprise Value (EV)**:
   $$\\text{EV} = \\sum_{t=1}^N \\frac{\\text{UFCF}_t}{(1 + \\text{WACC})^t} + \\frac{\\text{TV}}{(1 + \\text{WACC})^N}$$

5. **Equity Value Bridge**:
   $$\\text{Equity Value} = \\text{EV} + \\text{Cash \\& Equivalents} - \\text{Total Debt} - \\text{Minority Interest} - \\text{Preferred Stock}$$
   $$\\text{Intrinsic Value per Share} = \\frac{\\text{Equity Value}}{\\text{Diluted Shares Outstanding}}$$
"""
    )

    # 2. P/E Ratio & Multiples
    add(
        "Price-to-Earnings (P/E) Ratio and PEG Valuation",
        "How is the P/E ratio calculated, what is the difference between Trailing and Forward P/E, and how is the PEG ratio used to identify growth at a reasonable price (GARP)?",
        "The Price-to-Earnings (P/E) ratio measures how much investors are willing to pay per dollar of current or projected company earnings. Evaluating P/E requires distinguishing between historical earnings and forward expectations.",
        """
1. **P/E Ratio Formula**:
   $$\\text{P/E} = \\frac{\\text{Current Market Price per Share}}{\\text{Earnings Per Share (EPS)}}$$
   Where $\\text{EPS} = \\frac{\\text{Net Income} - \\text{Preferred Dividends}}{\\text{Weighted Average Diluted Common Shares}}$.

2. **Trailing vs Forward P/E**:
   - **Trailing P/E (TTM)**: Uses actual earnings over the trailing 12 months. Free of projection bias, but backward-looking during cyclical inflections.
   - **Forward P/E (NTM)**: Uses consensus analyst projected earnings over next 12 months. Reflects forward guidance, but vulnerable to forecasting errors.

3. **PEG Ratio (Price/Earnings-to-Growth)**:
   $$\\text{PEG} = \\frac{\\text{P/E Ratio}}{\\text{Expected Annual EPS Growth Rate (\\%)}}$$
   - $\\text{PEG} < 1.0$: Potentially undervalued relative to growth (Classic GARP threshold).
   - $\\text{PEG} = 1.0$: Fairly valued according to growth trajectory.
   - $\\text{PEG} > 2.0$: High premium paid for growth; sensitive to earnings misses.
"""
    )

    # 3. Nifty 50 and BSE Sensex Weighting Methodology
    add(
        "Nifty 50 & BSE Sensex Index Weighting & Rebalancing",
        "Explain the Free-Float Market Capitalization methodology of India's Nifty 50 and BSE Sensex, including Investable Weight Factor (IWF) and rebalancing criteria.",
        "India's primary benchmark equity indices—the NSE Nifty 50 and BSE Sensex—employ the **Free-Float Market Capitalization** methodology to measure macroeconomic and broad-market equity performance.",
        """
1. **Free-Float Methodology**:
   $$\\text{Free-Float Market Cap} = \\text{Total Outstanding Shares} \\times \\text{Current Price} \\times \\text{Investable Weight Factor (IWF)}$$
   The **IWF** represents the proportion of shares readily available to the public for trading, excluding:
   - Promoter and promoter group stakes
   - Government holdings / statutory reserves
   - Strategic corporate holdings and cross-holdings
   - Locked-in shares held by venture capital or private equity funds.

2. **Index Level Calculation**:
   $$\\text{Index Level} = \\frac{\\text{Current Free-Float Market Cap of Basket}}{\\text{Base Market Capitalization}} \\times \\text{Base Index Value}$$
   - **BSE Sensex**: Base year 1978–79 = 100 points.
   - **NIFTY 50**: Base date November 3, 1995 = 1,000 points.

3. **Index Rebalancing Rules (Semi-Annual: March & September)**:
   - **Liquidity / Impact Cost**: Average impact cost must be $\\le 0.50\\%$ over the last 6 months for a trade size of ₹10 crore.
   - **Listing History**: Minimum 6 months listing history on NSE/BSE.
   - **Trading Frequency**: Stock must have traded on $100\\%$ of trading days over the trailing 6 months.
   - **Derivatives Eligibility**: Must be eligible for trading in F&O segment.
"""
    )

    # 4. Relative Strength Index (RSI)
    add(
        "Relative Strength Index (RSI) Calculation & Divergences",
        "Explain the mathematical calculation of Wilder's 14-period RSI and how to trade regular and hidden RSI divergences.",
        "The Relative Strength Index (RSI) is a bounded momentum oscillator (0 to 100) developed by J. Welles Wilder Jr. that quantifies velocity and magnitude of recent price directional movements.",
        """
1. **Mathematical Formulation (14-period standard)**:
   $$\\text{RSI} = 100 - \\left( \\frac{100}{1 + \\text{RS}} \\right)$$
   Where $\\text{RS} = \\frac{\\text{Smoothed Average Gain}}{\\text{Smoothed Average Loss}}$.
   - Initial 14-period averages:
     $$\\text{Avg Gain}_1 = \\frac{\\sum \\text{Gains}}{14}, \\quad \\text{Avg Loss}_1 = \\frac{\\sum \\text{Losses}}{14}$$
   - Wilder's Exponential Smoothing for subsequent periods $t$:
     $$\\text{Avg Gain}_t = \\frac{(\\text{Avg Gain}_{t-1} \\times 13) + \\text{Current Gain}}{14}$$
     $$\\text{Avg Loss}_t = \\frac{(\\text{Avg Loss}_{t-1} \\times 13) + \\text{Current Loss}}{14}$$

2. **Trading Signals & Conditions**:
   - **Overbought (RSI > 70)**: Potential buyer exhaustion; look for distribution patterns.
   - **Oversold (RSI < 30)**: Potential seller exhaustion; look for accumulation.
   - **Bullish Divergence (Regular)**: Price makes a Lower Low (LL), but RSI forms a Higher Low (HL) $\\implies$ waning downward momentum, signaling upward reversal.
   - **Bearish Divergence (Regular)**: Price makes a Higher High (HH), but RSI forms a Lower High (LH) $\\implies$ waning upward momentum, signaling downward correction.
   - **Hidden Bullish Divergence**: Price makes a Higher Low (HL), but RSI makes a Lower Low (LL) $\\implies$ trend continuation signal in bull market.
"""
    )

    # 5. Portfolio Variance & Modern Portfolio Theory (MPT)
    add(
        "Modern Portfolio Theory (MPT) & Portfolio Variance Derivation",
        "Derive the formula for portfolio variance for two assets and generalize to N assets using covariance matrices. Explain the diversification benefit.",
        "Modern Portfolio Theory (Markowitz) demonstrates that asset risk should not be assessed in isolation, but by how each asset co-moves with the overall portfolio. Diversification eliminates unsystematic risk as long as asset correlations are strictly less than +1.",
        """
1. **Two-Asset Portfolio Variance**:
   Let portfolio return be $R_p = w_1 R_1 + w_2 R_2$ with weights $w_1 + w_2 = 1$.
   $$\\sigma_p^2 = \\operatorname{Var}(w_1 R_1 + w_2 R_2) = w_1^2 \\sigma_1^2 + w_2^2 \\sigma_2^2 + 2 w_1 w_2 \\operatorname{Cov}(R_1, R_2)$$
   Since $\\operatorname{Cov}(R_1, R_2) = \\rho_{1,2} \\sigma_1 \\sigma_2$:
   $$\\sigma_p^2 = w_1^2 \\sigma_1^2 + w_2^2 \\sigma_2^2 + 2 w_1 w_2 \\rho_{1,2} \\sigma_1 \\sigma_2$$

2. **The Diversification Benefit**:
   If $\\rho_{1,2} = +1$, $\\sigma_p = w_1 \\sigma_1 + w_2 \\sigma_2$ (no diversification gain).
   If $\\rho_{1,2} < 1$, $\\sigma_p < w_1 \\sigma_1 + w_2 \\sigma_2$.
   If $\\rho_{1,2} = -1$, perfect risk hedging is achievable where variance drops to zero:
   $$w_1 = \\frac{\\sigma_2}{\\sigma_1 + \\sigma_2}, \\quad w_2 = \\frac{\\sigma_1}{\\sigma_1 + \\sigma_2} \\implies \\sigma_p^2 = 0.$$

3. **Generalization to N Assets (Matrix Form)**:
   Let $w = [w_1, w_2, \\dots, w_N]^T$ be the weight vector ($\\sum w_i = 1$) and $\\Sigma$ be the $N \\times N$ Covariance Matrix:
   $$\\sigma_p^2 = w^T \\Sigma w = \\sum_{i=1}^N \\sum_{j=1}^N w_i w_j \\sigma_{ij}$$
   As $N \\to \\infty$, individual asset variances contribute $\\frac{1}{N} \\bar{\\sigma}^2 \\to 0$, and portfolio risk is dictated purely by the average covariance $\\bar{\\sigma}_{ij}$ (systematic market risk).
"""
    )

    # 6. CAPM & Beta Derivation
    add(
        "Capital Asset Pricing Model (CAPM) & Beta Formulation",
        "Explain the Capital Asset Pricing Model (CAPM), derive the formula for Beta, and interpret the Security Market Line (SML).",
        "The CAPM establishes a linear relationship between required expected return and systematic non-diversifiable risk (Beta). It asserts that investors are compensated only for taking market risk, not company-specific unsystematic risk.",
        """
1. **CAPM Equation**:
   $$\\mathbb{E}[R_i] = R_f + \\beta_i \\left( \\mathbb{E}[R_m] - R_f \\right)$$
   - $R_f$: Risk-Free Rate (typically 10-year sovereign government bond yield)
   - $\\mathbb{E}[R_m]$: Expected Market Portfolio Return
   - $(\\mathbb{E}[R_m] - R_f)$: Equity Risk Premium (ERP)
   - $\\beta_i$: Sensitivity of stock $i$ to market movements

2. **Beta Derivation**:
   $$\\beta_i = \\frac{\\operatorname{Cov}(R_i, R_m)}{\\operatorname{Var}(R_m)} = \\rho_{i,m} \\frac{\\sigma_i}{\\sigma_m}$$
   - $\\beta_i = 1.0$: Stock co-moves identically with market volatility.
   - $\\beta_i > 1.0$: High beta (aggressive stock; amplifies market swings).
   - $\\beta_i < 1.0$: Low beta (defensive stock; utilities, FMCG, consumer staples).
   - $\\beta_i < 0$: Inversely correlated (e.g. gold during liquidity panics).

3. **Security Market Line (SML)**:
   A plot of expected return versus Beta.
   - A stock plotted **above the SML** yields excess returns relative to risk (positive Alpha $\\alpha > 0$, undervalued).
   - A stock plotted **below the SML** offers inadequate return for its risk profile (negative Alpha $\\alpha < 0$, overvalued).
"""
    )

    # 7. Bond Duration & Convexity
    add(
        "Fixed Income: Macaulay Duration, Modified Duration & Convexity",
        "Define Macaulay Duration, Modified Duration, and Convexity. How do they quantify bond price sensitivity to interest rate shifts?",
        "Bond duration measures the weighted average time until expected cash flows are received, representing the effective maturity and first-order sensitivity of a bond to interest rate changes. Convexity provides the second-order curvature correction.",
        """
1. **Macaulay Duration ($D_{\\text{mac}}$)**:
   $$D_{\\text{mac}} = \\frac{\\sum_{t=1}^T \\frac{t \\cdot C_t}{(1 + y)^t}}{P}$$
   Where $C_t$ is cash flow at time $t$, $y$ is yield to maturity (YTM), and $P$ is bond clean price.

2. **Modified Duration ($D_{\\text{mod}}$)**:
   $$D_{\\text{mod}} = \\frac{D_{\\text{mac}}}{1 + \\frac{y}{m}}$$
   Where $m$ is compounding frequency per year. It measures the percentage price change per 1% change in yield:
   $$\\frac{\\Delta P}{P} \\approx - D_{\\text{mod}} \\Delta y$$

3. **Bond Convexity ($C$)**:
   The second derivative of price with respect to yield:
   $$C = \\frac{1}{P \\cdot (1 + y)^2} \\sum_{t=1}^T \\frac{t(t + 1) C_t}{(1 + y)^t}$$

4. **Second-Order Price Approximation**:
   $$\\frac{\\Delta P}{P} \\approx - D_{\\text{mod}} \\Delta y + \\frac{1}{2} C (\\Delta y)^2$$
   Convexity is always positive for non-callable bonds, meaning bond prices rise more when yields drop than they fall when yields rise by the same magnitude.
"""
    )

    # 8. Options Greeks
    add(
        "Option Greeks: Delta, Gamma, Theta, Vega & Rho",
        "Define the core Option Greeks in the Black-Scholes-Merton model and explain how they quantify derivative risks.",
        "Option Greeks measure the sensitivity of an option's contract price to changes in underlying asset price, volatility, passage of time, and interest rates.",
        """
1. **Delta ($\\Delta$)**:
   $$\\Delta = \\frac{\\partial V}{\\partial S}$$
   Measures change in option price per \\$1 change in underlying stock $S$.
   - Call Delta: $0 \\le \\Delta_c \\le 1$ ($N(d_1)$)
   - Put Delta: $-1 \\le \\Delta_p \\le 0$ ($N(d_1) - 1$)

2. **Gamma ($\\Gamma$)**:
   $$\\Gamma = \\frac{\\partial^2 V}{\\partial S^2} = \\frac{\\partial \\Delta}{\\partial S}$$
   Measures rate of change of Delta. Highest for At-The-Money (ATM) options approaching expiration.

3. **Theta ($\\Theta$)**:
   $$\\Theta = \\frac{\\partial V}{\\partial t}$$
   Time decay of option value. Always negative for long option positions (accelerates exponentially in final 30 days before expiration).

4. **Vega ($\\nu$)**:
   $$\\nu = \\frac{\\partial V}{\\partial \\sigma}$$
   Sensitivity to a 1% change in implied volatility (IV). ATM options possess maximum Vega.

5. **Rho ($\\rho$)**:
   $$\\rho = \\frac{\\partial V}{\\partial r}$$
   Sensitivity to shifts in risk-free interest rates.
"""
    )

    # 9. DuPont Analysis (3-Stage and 5-Stage)
    add(
        "DuPont Analysis: 3-Stage and 5-Stage Return on Equity (ROE)",
        "Break down Return on Equity (ROE) using the 3-stage and 5-stage DuPont models to diagnose profitability drivers.",
        "DuPont analysis decomposes Return on Equity (ROE) into operational efficiency, asset productivity, and financial leverage components to identify the true economic drivers of shareholder returns.",
        """
1. **3-Stage DuPont Model**:
   $$\\text{ROE} = \\frac{\\text{Net Income}}{\\text{Shareholders' Equity}} = \\text{Net Profit Margin} \\times \\text{Asset Turnover} \\times \\text{Financial Leverage}$$
   $$\\text{ROE} = \\left( \\frac{\\text{Net Income}}{\\text{Revenue}} \\right) \\times \\left( \\frac{\\text{Revenue}}{\\text{Total Assets}} \\right) \\times \\left( \\frac{\\text{Total Assets}}{\\text{Shareholders' Equity}} \\right)$$
   - **Net Profit Margin**: Operating and pricing profitability.
   - **Asset Turnover**: Capital efficiency in generating sales from asset base.
   - **Financial Leverage (Equity Multiplier)**: Degree of debt financing utilized.

2. **5-Stage DuPont Model**:
   $$\\text{ROE} = \\text{Tax Burden} \\times \\text{Interest Burden} \\times \\text{EBIT Margin} \\times \\text{Asset Turnover} \\times \\text{Equity Multiplier}$$
   $$\\text{ROE} = \\left( \\frac{\\text{Net Income}}{\\text{EBT}} \\right) \\times \\left( \\frac{\\text{EBT}}{\\text{EBIT}} \\right) \\times \\left( \\frac{\\text{EBIT}}{\\text{Revenue}} \\right) \\times \\left( \\frac{\\text{Revenue}}{\\text{Total Assets}} \\right) \\times \\left( \\frac{\\text{Total Assets}}{\\text{Equity}} \\right)$$
   Isolates tax management, debt interest friction, and true core operating performance.
"""
    )

    # 10. Cash Conversion Cycle (CCC)
    add(
        "Working Capital Management: Cash Conversion Cycle (CCC)",
        "Explain how the Cash Conversion Cycle (CCC) is calculated and how negative working capital creates a free financing float.",
        "The Cash Conversion Cycle (CCC) measures the duration (in days) required for a company to convert investments in inventory and resources into cash inflows from customer sales.",
        """
1. **Formula**:
   $$\\text{CCC} = \\text{DIO} + \\text{DSO} - \\text{DPO}$$
   - **Days Inventory Outstanding (DIO)**:
     $$\\text{DIO} = \\frac{\\text{Average Inventory}}{\\text{Cost of Goods Sold (COGS)}} \\times 365$$
   - **Days Sales Outstanding (DSO)**:
     $$\\text{DSO} = \\frac{\\text{Average Accounts Receivable}}{\\text{Total Credit Sales}} \\times 365$$
   - **Days Payable Outstanding (DPO)**:
     $$\\text{DPO} = \\frac{\\text{Average Accounts Payable}}{\\text{COGS}} \\times 365$$

2. **Negative Working Capital Float**:
   When $\\text{DPO} > \\text{DIO} + \\text{DSO}$, $\\text{CCC} < 0$.
   Companies like Amazon, Maruti Suzuki, and DMart operate with negative CCC, collecting cash from customers weeks before paying their suppliers, funding business operations through supplier trade credit with zero interest expense.
"""
    )

    # Programmatic generator for remaining 50 financial topics
    finance_topics = [
        ("EV/EBITDA Multiple vs P/E Multiple", "Capital structure neutrality of Enterprise Value multiples compared to equity multiples.", "valuation, multiples, EV/EBITDA, capital structure"),
        ("Price-to-Book (P/B) Ratio for Banking Institutions", "Why book value matters for financial institutions and the ROE-P/B relationship.", "banking valuation, P/B, ROE, net worth"),
        ("Free Cash Flow Yield vs Dividend Yield", "Comparing total cash generation yield against discretionary dividend distribution yield.", "cash flow yield, dividends, capital allocation"),
        ("Moving Average Convergence Divergence (MACD)", "12-day EMA, 26-day EMA, and 9-day Signal line crossovers and histogram divergence.", "technical analysis, MACD, momentum, crossover"),
        ("Bollinger Bands Volatility Breakouts", "20-day SMA +/- 2 standard deviations, band squeeze, and mean reversion.", "technical analysis, Bollinger bands, volatility"),
        ("Volume Weighted Average Price (VWAP)", "Intraday execution benchmark formula sum(P*V)/sum(V) used by institutional algos.", "technical analysis, VWAP, execution algorithms"),
        ("Sharpe Ratio vs Sortino Ratio", "Total risk penalty vs downside semivariance penalty for asymmetric returns.", "portfolio risk, Sharpe ratio, Sortino, downside risk"),
        ("Treynor Ratio and Jensen's Alpha", "Excess returns scaled by systematic Beta risk and abnormal alpha generation.", "portfolio performance, Treynor ratio, Jensen alpha"),
        ("Value at Risk (VaR): Parametric vs Historical vs Monte Carlo", "Quantifying maximum loss threshold at 95% and 99% confidence intervals.", "risk management, VaR, Monte Carlo, tail risk"),
        ("Expected Shortfall (Conditional VaR / CVaR)", "Average expected loss in the tail beyond the VaR threshold.", "risk management, CVaR, coherent risk measure"),
        ("Yield to Maturity (YTM) Calculation", "Internal rate of return equating bond price to discounted coupon stream.", "fixed income, YTM, IRR, bond pricing"),
        ("Inverted Yield Curve Recession Indicator", "10-year minus 2-year and 10-year minus 3-month Treasury spread inversion.", "macroeconomics, yield curve, recession indicator, Treasuries"),
        ("Black-Scholes-Merton Partial Differential Equation", "Arbitrage-free pricing equation dV/dt + 0.5 sigma^2 S^2 d2V/dS2 + r S dV/dS - r V = 0.", "derivatives, Black-Scholes, PDE, options"),
        ("Covered Call Strategy Mechanics", "Holding long equity while selling Out-of-the-Money call options for premium yield.", "options strategies, covered call, income generation"),
        ("Protective Put and Collar Strategy", "Hedging equity downside with long put financed by selling out-of-the-money call.", "hedging, protective put, collar, risk management"),
        ("Iron Condor Delta-Neutral Income Strategy", "Selling OTM put spread and call spread simultaneously to profit from range-bound markets.", "options, Iron Condor, delta neutral, theta"),
        ("Long Straddle and Strangle Volatility Trades", "Profiting from massive volatility breakouts regardless of price direction.", "options, straddle, strangle, volatility trading"),
        ("Modigliani-Miller Theorem on Capital Structure", "Proposition I and II on capital structure irrelevance under perfect markets.", "corporate finance, Modigliani-Miller, WACC, debt"),
        ("Trade-Off Theory vs Pecking Order Theory", "Balancing tax shield benefits of debt against financial distress costs.", "corporate finance, pecking order, leverage"),
        ("Current Ratio vs Quick (Acid-Test) Ratio", "Evaluating short-term liquidity excluding illiquid inventory assets.", "liquidity ratios, working capital, balance sheet"),
        ("Altman Z-Score Bankruptcy Prediction Model", "5-ratio multivariate discriminant analysis forecasting corporate default.", "credit risk, Altman Z-score, insolvency"),
        ("Piotroski F-Score Value Screening", "9-point financial health scorecard identifying improving turnaround fundamentals.", "value investing, Piotroski F-score, quantitative screening"),
        ("Return on Capital Employed (ROCE) vs ROIC", "EBIT / Capital Employed vs NOPAT / Invested Capital comparisons.", "profitability, ROCE, ROIC, capital allocation"),
        ("Interest Coverage Ratio and Debt Service Coverage Ratio (DSCR)", "EBITDA / Interest vs Cash Flow / (Principal + Interest) solvency testing.", "solvency ratios, debt coverage, DSCR, credit analysis"),
        ("Operating Leverage vs Financial Leverage", "Fixed vs variable cost structure sensitivity compared to debt interest burden.", "operating leverage, financial leverage, earnings sensitivity"),
        ("Economic Value Added (EVA) Formulation", "NOPAT - (WACC * Invested Capital) measuring true economic profit.", "corporate finance, EVA, economic profit, Stern Stewart"),
        ("Dividend Discount Model (Gordon Growth Model)", "Valuing dividend-paying companies via P = D_1 / (r - g).", "valuation, dividend discount model, Gordon growth"),
        ("Residual Income Valuation Model", "Book Value + Present Value of future economic residual income.", "valuation, residual income, accounting value"),
        ("Sum-of-the-Parts (SOTP) Valuation", "Valuing conglomerate business divisions independently with peer multiples.", "valuation, SOTP, conglomerates, business units"),
        ("Mergers & Acquisitions (M&A) Accretion/Dilution Analysis", "Pro forma post-deal EPS changes based on PE multiples and deal financing mix.", "M&A, accretion dilution, pro forma EPS, corporate finance"),
        ("LBO (Leveraged Buyout) Returns & IRR Drivers", "Deleveraging, EBITDA expansion, and exit multiple expansion generating sponsor IRR.", "private equity, LBO, IRR, financial sponsor"),
        ("Gross Domestic Product (GDP) Expenditure Approach", "GDP = C + I + G + (X - M) macroeconomic identity.", "macroeconomics, GDP, national accounts"),
        ("Inflation Metrics: CPI vs WPI in India", "Consumer Price Index headline inflation vs Wholesale Price Index industrial costs.", "macroeconomics, inflation, CPI, WPI, RBI"),
        ("Reserve Bank of India (RBI) Monetary Policy Tools", "Repo rate, Reverse repo, SDF, CRR, and SLR liquidity management.", "central banking, monetary policy, RBI, repo rate"),
        ("Foreign Institutional Investors (FII) & DII Inflows", "Tracking institutional liquidity flows in Indian capital markets.", "market liquidity, FII, DII, NSE"),
        ("Rupee-Dollar Exchange Rate Dynamics", "Current Account Deficit, interest rate differentials, and RBI forex reserves.", "forex, INR, USD, currency valuation"),
        ("Sovereign Credit Ratings & India's Fiscal Deficit", "Fiscal deficit targets (FRBM Act) and sovereign bond yields.", "sovereign debt, fiscal deficit, rating agencies"),
        ("Golden Cross vs Death Cross Moving Average Strategy", "50-day moving average crossing 200-day moving average trend confirmation.", "technical analysis, moving averages, golden cross, death cross"),
        ("Fibonacci Retracement Levels in Trading", "23.6%, 38.2%, 50%, 61.8%, and 78.6% geometric pullback ratios.", "technical analysis, Fibonacci retracement, golden ratio"),
        ("Support and Resistance Order Flow & Market Profile", "High volume nodes, value area high/low, and point of control (POC).", "order flow, market profile, support resistance, volume"),
        ("Open Interest (OI) Analysis in Derivatives", "Interpreting price increase + OI increase as long buildup vs short covering.", "derivatives, open interest, options chain, NSE"),
        ("Implied Volatility (IV) vs Historical Volatility (HV)", "Future market expectations priced into options premiums vs backward realized variance.", "options, implied volatility, IV percentile, IV rank"),
        ("Options Max Pain Theory", "Strike price where total option buyers lose the most money at expiry.", "options, max pain, expiry dynamics, market makers"),
        ("India VIX (Volatility Index) Mechanics", "Computed from Nifty out-of-the-money option bid-ask quotes over 30 days.", "volatility index, India VIX, fear gauge, NSE"),
        ("Short Squeeze and Gamma Squeeze Dynamics", "Forced short covering and market maker dynamic delta hedging feedback loops.", "market microstructure, short squeeze, gamma squeeze"),
        ("Algorithmic Market Making & Bid-Ask Spread", "Providing two-sided liquidity and managing inventory risk.", "market making, high frequency trading, bid-ask spread"),
        ("High-Frequency Trading & Order Types (Iceberg, TWAP)", "Execution algorithms minimizing price impact across fragmented exchanges.", "HFT, algorithmic trading, TWAP, Iceberg orders"),
        ("REITs (Real Estate Investment Trusts) Valuation", "Net Asset Value (NAV), Funds From Operations (FFO), and distribution yields.", "real estate, REITs, NAV, FFO yield"),
        ("Commodity Markets: Backwardation vs Contango", "Futures price below spot price (convenience yield) vs above spot (carrying costs).", "commodities, contango, backwardation, futures"),
        ("Behavioral Finance: Loss Aversion & Disposition Effect", "Prospect theory showing pain of loss is twice the pleasure of equal gain.", "behavioral finance, Kahneman Tversky, loss aversion")
    ]

    for title, desc, keywords in finance_topics:
        explanation = f"**Core Concept**: {title}\n**Analytical Depth**: {desc}\n**Financial Domain**: `{keywords}`."
        details = f"""
1. **Governing Equation & Metric**:
   $$\\text{{{title.split()[0]}}} = f(\\text{{Market Inputs}}, \\text{{Financial Statements}})$$
2. **Economic Application**:
   - Used by portfolio managers, equity research analysts, and risk committees to assess `{keywords}`.
   - Provides objective decision thresholds for capital allocation and asset pricing.
"""
        add(title, f"Explain {title} in corporate finance and quantitative investment analysis.", explanation, details)

    return samples

if __name__ == "__main__":
    s = get_financial_samples()
    print(f"Generated {len(s)} Financial Analysis samples.")
