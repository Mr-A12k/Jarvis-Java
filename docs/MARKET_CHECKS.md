# Market quote checks

The realtime quote integration checks use Yahoo Finance's public chart endpoint and are disabled by default. They are read-only research checks: they retrieve index quotes and never create, submit, or manage orders.

## Run the live checks

From `backend` in PowerShell:

```powershell
$env:JARVIS_LIVE_MARKET_TESTS = 'true'
mvn -Dtest=LiveMarketQuoteIntegrationTest test
```

The suite checks NIFTY 50 (`^NSEI`) and Sensex (`^BSESN`) in INR, plus S&P 500 (`^GSPC`) and Nasdaq Composite (`^IXIC`) in USD. It verifies positive finite prices, expected currency, an exchange-provided quote timestamp, a retrieval timestamp, and a Yahoo quote source link. When the market is closed, a quote timestamp can legitimately be older; the check rejects missing timestamps and timestamps after retrieval, and does not label closed-market data as live.

Unset `JARVIS_LIVE_MARKET_TESTS` (or set it to anything other than `true`, `1`, or `yes`) to skip network-dependent checks during ordinary test runs. Provider outages, throttling, or network restrictions cause the opted-in test to fail rather than substitute simulated prices.
