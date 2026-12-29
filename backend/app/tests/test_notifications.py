import pytest

from app.core.config import settings
from app.services.notifications import format_signal, send_telegram_message


class TelegramResponse:
    is_error = False
    status_code = 200

    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


def test_send_telegram_message_sends_and_checks_success(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", "test-token")
    monkeypatch.setattr(settings, "telegram_chat_id", "test-chat")
    calls = {}

    def fake_post(url, **kwargs):
        calls["url"] = url
        calls.update(kwargs)
        return TelegramResponse({"ok": True, "result": {"message_id": 42}})

    monkeypatch.setattr("app.services.notifications.httpx.post", fake_post)

    result = send_telegram_message("BUY alert")

    assert result == "42"
    assert calls["json"] == {"chat_id": "test-chat", "text": "BUY alert"}
    assert calls["timeout"] == 15
    assert "test-token" in calls["url"]


def test_send_telegram_message_fails_when_api_rejects(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", "test-token")
    monkeypatch.setattr(settings, "telegram_chat_id", "test-chat")
    monkeypatch.setattr(
        "app.services.notifications.httpx.post",
        lambda *args, **kwargs: TelegramResponse(
            {"ok": False, "description": "chat not found"}
        ),
    )

    with pytest.raises(RuntimeError, match="chat not found"):
        send_telegram_message("BUY alert")


def test_send_telegram_message_requires_configuration(monkeypatch):
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    monkeypatch.setattr(settings, "telegram_chat_id", "")

    with pytest.raises(RuntimeError, match="must be configured"):
        send_telegram_message("BUY alert")


def test_buy_alert_format_contains_all_trigger_conditions():
    subject, body = format_signal({
        "symbol": "TEST",
        "signal": "BUY",
        "cmp": 100,
        "difference": 2,
        "yearly": "BUY",
        "monthly": "BUY",
        "anniversary_high": "BUY",
        "anniversary_low": "BUY",
        "timestamp": "2026-11-28T00:00:00+00:00",
        "test": True,
    })

    assert subject == "STOCK BUY SIGNAL - TEST"
    assert body.startswith("TEST ALERT ONLY - not a real stock signal.")
    assert "All four BUY conditions are satisfied." in body
    for condition in ("Yearly Swing", "Monthly Swing", "Anniversary High", "Anniversary Low"):
        assert f"{condition}: BUY" in body
