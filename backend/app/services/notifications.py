import hashlib
import httpx
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.models import NotificationHistory, NotificationOutbox


def signal_event_id(symbol: str, signal: str, data_timestamp: str) -> str:
    raw = f"{symbol}|{signal}|{data_timestamp}"
    return hashlib.sha256(raw.encode()).hexdigest()


def queue_signal_notifications(db: Session, stock, signal: str, timestamp):
    if not settings.notifications_enabled or signal == "HOLD":
        return
    payload = {
        "symbol": stock.symbol,
        "signal": signal,
        "cmp": stock.cmp,
        "difference": stock.difference,
        "yearly": stock.yearly_swing,
        "monthly": stock.monthly_swing,
        "anniversary_high": stock.anniversary_high,
        "anniversary_low": stock.anniversary_low,
        "timestamp": timestamp.isoformat() if timestamp else None,
    }
    event_id = signal_event_id(stock.symbol, signal, payload["timestamp"] or "")
    for channel in ("telegram", "gmail"):
        exists = db.query(NotificationOutbox).filter_by(event_id=f"{event_id}:{channel}").first()
        if not exists:
            db.add(NotificationOutbox(
                event_id=f"{event_id}:{channel}", channel=channel, payload=payload
            ))


def format_signal(payload):
    subject = f"STOCK {payload['signal']} SIGNAL - {payload['symbol']}"
    prefix = "TEST ALERT ONLY - not a real stock signal.\n\n" if payload.get("test") else ""
    body = f"""{prefix}Stock {payload['signal']} Signal Triggered.

Symbol: {payload['symbol']}
CMP: {payload['cmp']}
Difference: {payload['difference']}

Triggered Conditions:
- Yearly Swing: {payload['yearly']}
- Monthly Swing: {payload['monthly']}
- Anniversary High: {payload['anniversary_high']}
- Anniversary Low: {payload['anniversary_low']}
Signal Type: {payload['signal']}
Signal Date: {payload['timestamp']}

All four {payload['signal']} conditions are satisfied.
"""
    return subject, body


def send_telegram_message(text: str) -> str:
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        raise RuntimeError("Telegram bot token and chat ID must be configured")

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        response = httpx.post(
            url,
            json={"chat_id": settings.telegram_chat_id, "text": text},
            timeout=15,
        )
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Telegram request failed ({type(exc).__name__})") from None

    if response.is_error:
        raise RuntimeError(f"Telegram API returned HTTP {response.status_code}")

    try:
        result = response.json()
    except ValueError:
        raise RuntimeError("Telegram API returned an invalid response") from None

    if not isinstance(result, dict) or result.get("ok") is not True:
        description = result.get("description", "request was rejected") if isinstance(result, dict) else "request was rejected"
        raise RuntimeError(f"Telegram API rejected the message: {description}")

    message = result.get("result", {})
    return str(message.get("message_id", "delivered")) if isinstance(message, dict) else "delivered"


def queue_test_buy_notification(db: Session) -> NotificationOutbox:
    from uuid import uuid4

    from datetime import datetime, timezone

    timestamp = datetime.now(timezone.utc).isoformat()
    item = NotificationOutbox(
        event_id=f"telegram-test-buy:{uuid4()}",
        channel="telegram",
        payload={
            "symbol": "TEST",
            "signal": "BUY",
            "cmp": "sample",
            "difference": "sample",
            "yearly": "BUY",
            "monthly": "BUY",
            "anniversary_high": "BUY",
            "anniversary_low": "BUY",
            "timestamp": timestamp,
            "test": True,
        },
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def deliver_pending(db: Session, event_ids: list[str] | None = None):
    results = []
    query = db.query(NotificationOutbox).filter_by(status="pending")
    if event_ids is not None:
        query = query.filter(NotificationOutbox.event_id.in_(event_ids))
    for item in query.limit(100).all():
        try:
            subject, body = format_signal(item.payload)
            if item.channel == "telegram":
                response = send_telegram_message(f"{subject}\n\n{body}")
            elif item.channel == "gmail" and settings.gmail_refresh_token:
                import base64
                from email.mime.text import MIMEText

                from google.oauth2.credentials import Credentials
                from googleapiclient.discovery import build

                credentials = Credentials(
                    None,
                    refresh_token=settings.gmail_refresh_token,
                    token_uri="https://oauth2.googleapis.com/token",
                    client_id=settings.gmail_client_id,
                    client_secret=settings.gmail_client_secret,
                )
                gmail = build("gmail", "v1", credentials=credentials)
                message = MIMEText(body)
                message["to"] = settings.gmail_recipient
                message["subject"] = subject
                encoded = base64.urlsafe_b64encode(message.as_bytes()).decode()
                gmail.users().messages().send(
                    userId="me", body={"raw": encoded}
                ).execute()
                response = "delivered"
            elif item.channel == "telegram":
                raise RuntimeError("Telegram is not configured")
            elif item.channel == "gmail" and not settings.gmail_refresh_token:
                raise RuntimeError("Gmail is not configured")
            item.status = "sent"
            db.add(NotificationHistory(event_id=item.event_id, channel=item.channel,
                                       status="sent", response=response))
            results.append({"event_id": item.event_id, "status": "sent"})
        except Exception as exc:
            item.attempts += 1
            item.last_error = str(exc)
            db.add(NotificationHistory(event_id=item.event_id, channel=item.channel,
                                       status="failed", response=str(exc)))
            results.append({"event_id": item.event_id, "status": "failed", "error": str(exc)})
        db.commit()
    return results
