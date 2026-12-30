# Stock Signal Intelligence Platform

An MVP FastAPI, PostgreSQL, APScheduler, React, and Google Sheets application for monitoring four-column combined stock signals.

## Important
- This project preserves the configured column names and formula results. It does not contain your proprietary formulas.
- It is an alerting application only and does not place broker orders.
- Market prices are delayed/end-of-day unless changed in the source integration.

## Quick start

1. Copy `.env.example` to `.env` and configure PostgreSQL, Google, Telegram, and Gmail.
2. Start all services:
   ```bash
   docker compose up --build
   ```
3. Open `http://localhost:5173`.
4. Open API documentation at `http://localhost:8000/docs`.

## Google Sheets setup
1. Create a Google Cloud project and enable Google Sheets API.
2. Create a service account and download its JSON key.
3. Share the spreadsheet with `client_email` from the key.
4. Set `GOOGLE_SPREADSHEET_ID`, `GOOGLE_WORKSHEET_NAME`, and `GOOGLE_SERVICE_ACCOUNT_JSON`.
5. Keep formula columns unchanged or update `DEFAULT_COLUMN_NAMES` in `backend/app/services/column_mapping.py`.

## Telegram
1. Create a bot with BotFather and set `TELEGRAM_BOT_TOKEN`.
2. Get a chat ID and set `TELEGRAM_CHAT_ID`.
3. Configure `ADMIN_API_KEY`, then call `POST /api/notifications/test` with the `X-API-Key` header to send a sample BUY message. The sample is labeled as a test, not a live stock signal.

Automatic Telegram alerts are queued when a stock transitions into BUY (and on BUY/SELL reversals). Repeated same-direction signals do not generate duplicate alerts. The configured bot token and chat ID are required.

For alerts on changes in any individual signal column in the linked Nifty50 worksheet, use [google_apps_script/telegram_signal_alerts.gs](./google_apps_script/telegram_signal_alerts.gs):
1. Open the spreadsheet and select **Extensions → Apps Script**. Paste the script into the editor and save.
2. In **Project Settings → Script properties**, add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
3. Run `setupTelegramSignalAlerts` once and approve the requested permissions. It records the current values as a baseline and checks for formula or cell value changes every hour.
4. Run `sendTelegramTestAlert` to test Telegram delivery without changing spreadsheet values. To test detection, then change a signal's source so it flips directly between BUY and SELL; leave the trigger installed and allow up to an hour for the alert.

The script sends an alert only when the Anniversary High or Anniversary Low column changes directly between BUY and SELL (or SELL and BUY). Each alert includes that row's Anniversary Date. Yearly Swing and Monthly Swing changes are ignored. The spreadsheet and bot credentials must be accessible to the Google account that owns the Apps Script trigger.

## Gmail
Create an OAuth 2.0 web or desktop credential, obtain a refresh token with Gmail send scope, and set `GMAIL_CLIENT_ID`, `GMAIL_CLIENT_SECRET`, `GMAIL_REFRESH_TOKEN`, `GMAIL_SENDER`, and `GMAIL_RECIPIENT`.

## Backend development
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/stock_app
uvicorn app.main:app --reload
pytest
python worker.py
```

## Scheduler and holidays
The separate scheduler worker runs Monday-Friday at 16:00 Asia/Kolkata. Add NSE holidays as ISO dates in `NSE_HOLIDAYS`.

## Deployment
Deploy PostgreSQL/Supabase, the FastAPI Docker service, and scheduler worker as separate processes. Deploy the frontend from `Dockerfile.frontend` or to a static React host. Restrict the `X-API-Key` administration header to trusted clients.
