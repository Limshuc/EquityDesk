# EquityDesk public pilot

A deployable HTML + FastAPI dashboard. The browser calls `/api/prices/{symbol}`; only the backend calls Alpha Vantage. No API key appears in the frontend. Charts, ST/MT/LT, raw/adjusted closing prices and small loaded-stock rankings are included.

## Deploy to Render using GitHub

1. Create a **private** GitHub repository and upload the contents of this folder (not the enclosing ZIP).
2. In Render, create a new Blueprint using the repository and `render.yaml`, or create a Docker web service using the Dockerfile.
3. Set the environment variable `ALPHA_VANTAGE_KEY` to a **new, rotated** Alpha Vantage key using Render's secret environment settings. Do not commit `.env`.
4. Deploy, open the URL supplied by Render, and test `/api/health` and `NYSE:IBM`.
5. If a free plan is not available to your account, choose a different provider or revisit the S$0 hosting constraint. No public deployment has been performed by this package.

## Known limits

- **Not production-ready for public launch.** No user accounts, authentication, abuse prevention beyond per-symbol daily refresh, monitoring, provider license review, or 1,000-stock ingestion.
- The free Alpha Vantage tier has a low request quota; new public tickers can consume it quickly. Real-time and 15-minute delayed US data require suitable entitlements. The app shows daily historical data, **not real-time quotes**.
- Adjusted full-history endpoints may not be accessible on your free plan; the app reports missing data rather than inventing it.
- SQLite is stored in the container. Free hosting may reset the filesystem and clear the cache. Persistent storage needs a separate database or disk.
- Date range is capped at 2010-01-01 through 2026-12-24, as previously requested.
- The ranking only covers tickers users have loaded in that browser session; it is **not** an exchange-wide top five.
- Navigation headings other than the chart interface are placeholders.

## Local testing

`pip install -r requirements.txt`

Set `ALPHA_VANTAGE_KEY` in your terminal environment (do not paste it into chat), then run:

`uvicorn app:app --reload`

Visit http://127.0.0.1:8000.
