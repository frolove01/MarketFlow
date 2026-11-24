"""API behaviour on a temporary SQLite database (see conftest.py)."""
import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.models.economic_event import EconomicEvent
from app.services.clock import get_now

BIG_TELEGRAM_ID = 7_123_456_789  # does not fit into 32 bits


def make_init_data(user_id: int = BIG_TELEGRAM_ID, auth_date: int | None = None, token: str | None = None) -> str:
    fields = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAH-test",
        "user": json.dumps({"id": user_id, "first_name": "Test", "username": "tester"}),
    }
    check = "\n".join(f"{key}={value}" for key, value in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", (token or settings.telegram_bot_token).encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(fields)


def auth(user_id: int = BIG_TELEGRAM_ID) -> dict[str, str]:
    return {"Authorization": f"tma {make_init_data(user_id)}"}


@pytest.fixture()
def client(db):
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def freeze(moment: datetime) -> None:
    app.dependency_overrides[get_now] = lambda: moment


def add_event(db, *, impact="HIGH", currency="USD", when: datetime, title="Event", event_date=None):
    db.add(
        EconomicEvent(
            title=title,
            currency=currency,
            impact=impact,
            source="forexfactory",
            event_hash=f"{impact}-{currency}-{title}-{when.isoformat()}",
            datetime_utc=when,
            event_date=event_date,
        )
    )
    db.commit()


# ---- reference and events ---------------------------------------------------------------------


def test_reference(client):
    data = client.get("/api/v1/reference/").json()
    assert len(data["timezones"]) == 16
    assert [item["offset"] for item in data["timezones"]][:5] == [-8, -7, -6, -5, -4]
    instruments = {i["id"]: i["currencies"] for g in data["instrument_groups"] for i in g["instruments"]}
    assert len(instruments) == 10
    assert instruments["GER40"] == ["EUR", "USD"] and instruments["XAU/USD"] == ["USD"]
    assert data["default_session"] == {"from": "10:00", "to": "18:00", "utc_offset": 3}


def test_events_return_only_high_impact(client, db):
    base = datetime(2026, 1, 5, 12, 0)
    add_event(db, impact="HIGH", when=base, title="High")
    add_event(db, impact="MEDIUM", when=base, title="Medium")
    add_event(db, impact="HOLIDAY", when=base, title="Holiday")

    events = client.get("/api/v1/events/", params={"impact": "LOW,MEDIUM,HOLIDAY"}).json()["events"]
    assert [event["title"] for event in events] == ["High"]


def test_events_currency_filter_and_window(client, db):
    add_event(db, currency="USD", when=datetime(2026, 1, 5, 12, 0), title="USD")
    add_event(db, currency="EUR", when=datetime(2026, 1, 5, 13, 0), title="EUR")
    events = client.get("/api/v1/events/", params={"currency": "eur"}).json()["events"]
    assert [event["title"] for event in events] == ["EUR"]
    events = client.get("/api/v1/events/", params={"to": "2026-01-05T12:30:00Z"}).json()["events"]
    assert [event["title"] for event in events] == ["USD"]
    assert events[0]["datetime_utc"] == "2026-01-05T12:00:00Z"


def test_events_cannot_be_created_over_api(client):
    assert client.post("/api/v1/events/", json={"title": "x"}).status_code == 405


# ---- authorization ----------------------------------------------------------------------------


def test_settings_require_authorization(client):
    assert client.get("/api/v1/me/settings").status_code == 401
    assert client.put("/api/v1/me/settings", json={}).status_code == 401
    assert client.get("/api/v1/me/status").status_code == 401


def test_invalid_signature_is_rejected(client):
    headers = {"Authorization": f"tma {make_init_data(token='999:OTHER')}"}
    assert client.get("/api/v1/me/settings", headers=headers).status_code == 401


def test_expired_init_data_is_rejected(client):
    old = int(time.time()) - settings.telegram_init_data_max_age_seconds - 60
    headers = {"Authorization": f"tma {make_init_data(auth_date=old)}"}
    assert client.get("/api/v1/me/settings", headers=headers).status_code == 401


def test_big_telegram_id_is_supported(client):
    response = client.get("/api/v1/me/settings", headers=auth(BIG_TELEGRAM_ID))
    assert response.status_code == 200
    assert response.json()["telegram_id"] == BIG_TELEGRAM_ID


# ---- settings semantics -----------------------------------------------------------------------


def test_default_settings(client):
    data = client.get("/api/v1/me/settings", headers=auth()).json()
    assert data["utc_offset"] == 3
    assert data["trading_from"] is None and data["trading_to"] is None
    assert data["instruments"] == []
    assert data["news_notifications"] is False
    assert data["custom_logic_active"] is False
    assert "impacts" not in data and "news_window" not in data


def test_utc_on_main_screen_keeps_default_logic(client):
    response = client.put("/api/v1/me/utc", json={"utc_offset": -5}, headers=auth())
    assert response.status_code == 200
    assert response.json()["utc_offset"] == -5
    assert response.json()["custom_logic_active"] is False


def test_real_change_in_settings_switches_to_custom_logic(client):
    response = client.put("/api/v1/me/settings", json={"utc_offset": 1}, headers=auth())
    assert response.json()["utc_offset"] == 1
    assert response.json()["custom_logic_active"] is True
    # The flag is persistent and is not switched off by later requests.
    assert client.get("/api/v1/me/settings", headers=auth()).json()["custom_logic_active"] is True
    assert client.put("/api/v1/me/utc", json={"utc_offset": 3}, headers=auth()).json()["custom_logic_active"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"utc_offset": 3},
        {"news_notifications": False},
        {"instruments": []},
        {"trading_from": None, "trading_to": None},
    ],
)
def test_settings_request_without_changes_keeps_default_logic(client, payload):
    assert client.put("/api/v1/me/settings", json=payload, headers=auth()).json()["custom_logic_active"] is False


def test_trading_session_and_instruments(client):
    payload = {"trading_from": "22:00", "trading_to": "06:00", "instruments": ["US30", "EUR/USD", "US30"]}
    data = client.put("/api/v1/me/settings", json=payload, headers=auth()).json()
    assert (data["trading_from"], data["trading_to"]) == ("22:00", "06:00")
    assert data["instruments"] == ["EUR/USD", "US30"]  # unique, canonical order

    cleared = client.put("/api/v1/me/settings", json={"trading_from": None, "trading_to": None}, headers=auth()).json()
    assert cleared["trading_from"] is None and cleared["trading_to"] is None
    assert cleared["instruments"] == ["EUR/USD", "US30"]


def test_news_notifications_toggle(client):
    on = client.put("/api/v1/me/settings", json={"news_notifications": True}, headers=auth()).json()
    assert on["news_notifications"] is True and on["custom_logic_active"] is True


@pytest.mark.parametrize(
    "payload",
    [
        {"utc_offset": 11},
        {"utc_offset": 5.5},
        {"utc_offset": None},
        {"trading_from": "10:00", "trading_to": "10:00"},
        {"trading_from": "10:00"},
        {"trading_from": "10:00", "trading_to": None},
        {"trading_from": "25:00", "trading_to": "10:00"},
        {"trading_from": "9:00", "trading_to": "18:00"},
        {"instruments": ["BTC/USD"]},
        {"instruments": None},
        {"news_notifications": None},
    ],
)
def test_settings_validation(client, payload):
    assert client.put("/api/v1/me/settings", json=payload, headers=auth()).status_code == 422


def test_invalid_utc_on_main_screen(client):
    assert client.put("/api/v1/me/utc", json={"utc_offset": 12}, headers=auth()).status_code == 422


def test_settings_are_per_user(client):
    client.put("/api/v1/me/settings", json={"utc_offset": 9}, headers=auth(1001))
    assert client.get("/api/v1/me/settings", headers=auth(1002)).json()["utc_offset"] == 3


# ---- status endpoints -------------------------------------------------------------------------


def test_default_status_endpoint(client, db):
    freeze(datetime(2026, 1, 5, 8, 30, tzinfo=timezone.utc))  # Monday 11:30 UTC+3
    data = client.get("/api/v1/status/").json()
    assert data["text"] == "Market — Tradable" and data["color"] == "green" and data["code"] == "TRADABLE"
    assert data["session"] == {"from": "10:00", "to": "18:00", "utc_offset": 3, "is_default": True}
    assert data["server_time"] == "2026-01-05T08:30:00Z"


def test_default_status_with_news_from_database(client, db):
    add_event(db, when=datetime(2026, 1, 5, 7, 45))  # 10:45 UTC+3
    freeze(datetime(2026, 1, 5, 7, 20, tzinfo=timezone.utc))  # 10:20 UTC+3
    assert client.get("/api/v1/status/").json()["text"] == "Market — Not Tradable (News soon)"
    freeze(datetime(2026, 1, 5, 7, 45, tzinfo=timezone.utc))
    assert client.get("/api/v1/status/").json()["text"] == "Market — Not Tradable (News)"


def test_untimed_high_event_does_not_open_a_news_window(client, db):
    when = datetime(2026, 1, 5, 7, 45)
    db.add(
        EconomicEvent(title="Elections", currency="USD", impact="HIGH", source="forexfactory", event_hash="allday",
                      datetime_utc=when, is_all_day=True)
    )
    db.commit()
    freeze(datetime(2026, 1, 5, 7, 45, tzinfo=timezone.utc))
    assert client.get("/api/v1/status/").json()["code"] == "TRADABLE"


def test_default_status_rejects_unknown_utc(client):
    assert client.get("/api/v1/status/", params={"utc_offset": 12}).status_code == 422


def test_public_status_with_custom_parameters(client, db):
    freeze(datetime(2026, 1, 5, 16, 30, tzinfo=timezone.utc))  # Monday 19:30 UTC+3
    default = client.get("/api/v1/status/", params={"trading_from": "10:00", "trading_to": "22:00"}).json()
    assert default["code"] == "LOW_LIQUIDITY"  # custom_logic_active is false: the session is ignored

    custom = client.get(
        "/api/v1/status/",
        params={"custom_logic_active": "true", "trading_from": "10:00", "trading_to": "22:00", "instruments": "US30,EUR/USD"},
    ).json()
    assert custom["code"] == "TRADABLE" and custom["custom_logic_active"] is True
    assert custom["session"]["is_default"] is False


@pytest.mark.parametrize(
    "params",
    [
        {"trading_from": "10:00"},
        {"trading_from": "10:00", "trading_to": "10:00"},
        {"instruments": "BTC/USD"},
    ],
)
def test_public_status_validates_parameters(client, params):
    assert client.get("/api/v1/status/", params=params).status_code == 422


def test_init_data_lifetime_is_seven_days():
    assert settings.telegram_init_data_max_age_seconds == 7 * 24 * 60 * 60


def test_user_status_follows_settings(client, db):
    freeze(datetime(2026, 1, 5, 16, 30, tzinfo=timezone.utc))  # Monday 19:30 UTC+3
    assert client.get("/api/v1/me/status", headers=auth()).json()["text"] == "Market — Not Tradable (Low liquidity)"

    # UTC on the main screen does not change the logic: still default, absolute window.
    client.put("/api/v1/me/utc", json={"utc_offset": 5}, headers=auth())
    data = client.get("/api/v1/me/status", headers=auth()).json()
    assert data["code"] == "LOW_LIQUIDITY" and data["custom_logic_active"] is False

    client.put("/api/v1/me/settings", json={"trading_from": "10:00", "trading_to": "18:00"}, headers=auth())
    data = client.get("/api/v1/me/status", headers=auth()).json()
    assert data["text"] == "Market — Not your trading session" and data["color"] == "red"
    assert data["session"] == {"from": "10:00", "to": "18:00", "utc_offset": 5, "is_default": False}


def test_user_status_uses_instrument_currencies_for_bank_holiday(client, db):
    add_event(db, impact="HOLIDAY", currency="JPY", when=datetime(2026, 1, 5), event_date=datetime(2026, 1, 5), title="JP")
    freeze(datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc))
    client.put("/api/v1/me/settings", json={"instruments": ["USD/JPY"]}, headers=auth())
    assert client.get("/api/v1/me/status", headers=auth()).json()["code"] == "BANK_HOLIDAY"
    client.put("/api/v1/me/settings", json={"instruments": ["XAU/USD"]}, headers=auth())
    assert client.get("/api/v1/me/status", headers=auth()).json()["code"] == "TRADABLE"


def test_user_events_follow_instruments(client, db):
    when = datetime(2026, 1, 5, 12, 0)
    add_event(db, currency="USD", when=when, title="USD event")
    add_event(db, currency="GBP", when=when, title="GBP event")
    add_event(db, impact="HOLIDAY", currency="USD", when=when, title="Holiday")
    freeze(datetime(2026, 1, 5, 6, 0, tzinfo=timezone.utc))

    titles = lambda: sorted(e["title"] for e in client.get("/api/v1/me/events", headers=auth()).json()["events"])
    assert titles() == ["GBP event", "USD event"]  # no instruments: every currency
    client.put("/api/v1/me/settings", json={"instruments": ["GBP/USD"]}, headers=auth())
    assert titles() == ["GBP event", "USD event"]
    client.put("/api/v1/me/settings", json={"instruments": ["US100"]}, headers=auth())
    assert titles() == ["USD event"]


def test_user_events_default_window_is_48_hours(client, db):
    add_event(db, when=datetime(2026, 1, 6, 11, 59), title="inside")
    add_event(db, when=datetime(2026, 1, 7, 12, 1), title="outside")
    freeze(datetime(2026, 1, 5, 12, 0, tzinfo=timezone.utc))
    titles = [e["title"] for e in client.get("/api/v1/me/events", headers=auth()).json()["events"]]
    assert titles == ["inside"]


# ---- telegram webhook -------------------------------------------------------------------------


def test_webhook_works_without_the_secret_variable(client, monkeypatch):
    """render.yaml does not define TELEGRAM_WEBHOOK_SECRET: the app must start and accept the webhook without it."""
    from app.config import Settings

    monkeypatch.delenv("TELEGRAM_WEBHOOK_SECRET", raising=False)
    fresh = Settings()
    assert fresh.telegram_webhook_secret == ""

    monkeypatch.setattr(settings, "telegram_webhook_secret", fresh.telegram_webhook_secret)
    update = {"message": {"text": "hello", "chat": {"id": 1}}}
    assert client.post("/api/v1/telegram/webhook", json=update).status_code == 200  # no header, no secret


def test_webhook_secret(client, monkeypatch):
    update = {"message": {"text": "hello", "chat": {"id": 1}}}
    assert client.post("/api/v1/telegram/webhook", json=update).status_code == 200  # check is off while the secret is empty

    monkeypatch.setattr(settings, "telegram_webhook_secret", "s3cret")
    assert client.post("/api/v1/telegram/webhook", json=update).status_code == 401
    bad = {"X-Telegram-Bot-Api-Secret-Token": "wrong"}
    assert client.post("/api/v1/telegram/webhook", json=update, headers=bad).status_code == 401
    good = {"X-Telegram-Bot-Api-Secret-Token": "s3cret"}
    assert client.post("/api/v1/telegram/webhook", json=update, headers=good).status_code == 200
