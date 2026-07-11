from fastapi.testclient import TestClient

from app.main import app
from app.auth.store import login_attempts, users
from app.state import alert_events, alerts, notifications

client = TestClient(app)


def login(email: str | None = None, password: str = "Strong123", role: str = "USER") -> dict[str, str]:
    address = email or f"alerts-{len(users) + 1}@example.com"
    response = client.post("/auth/register", json={"email": address, "password": password, "full_name": "Alerts User"})
    if response.status_code == 409:
        response = client.post("/auth/login", json={"email": address, "password": password})
    assert response.status_code in {200, 201}
    body = response.json()
    users[body["user"]["id"]]["role"] = role
    return {"Authorization": f"Bearer {body['access_token']}"}


def setup_function():
    alerts.clear()
    alert_events.clear()
    notifications.clear()
    login_attempts.clear()


def test_alert_create_update_toggle_delete() -> None:
    headers = login()
    created = client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "PRICE_ABOVE", "threshold_value": 250})
    assert created.status_code == 201
    assert "üzerine" in created.json()["label"]
    alert_id = created.json()["id"]
    updated = client.put(f"/alerts/{alert_id}", headers=headers, json={"threshold_value": 300, "condition": {}, "timeframe": "1d", "trigger_once": False, "is_active": True})
    toggled = client.post(f"/alerts/{alert_id}/toggle", headers=headers)
    deleted = client.delete(f"/alerts/{alert_id}", headers=headers)
    assert updated.json()["threshold_value"] == 300
    assert toggled.json()["is_active"] is False
    assert deleted.json()["status"] == "deleted"


def test_alert_user_isolation() -> None:
    first = client.post("/auth/register", json={"email": "alertiso1@example.com", "password": "Strong123", "full_name": "A One"}).json()
    second = client.post("/auth/register", json={"email": "alertiso2@example.com", "password": "Strong123", "full_name": "A Two"}).json()
    h1 = {"Authorization": f"Bearer {first['access_token']}"}
    h2 = {"Authorization": f"Bearer {second['access_token']}"}
    created = client.post("/alerts", headers=h1, json={"symbol": "THYAO", "alert_type": "PRICE_BELOW", "threshold_value": 999})
    assert client.get("/alerts", headers=h1).json()
    assert client.get("/alerts", headers=h2).json() == []
    assert client.post(f"/alerts/{created.json()['id']}/toggle", headers=h2).status_code == 404


def test_price_above_and_below_triggers_create_notifications() -> None:
    headers = login()
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "PRICE_ABOVE", "threshold_value": 1})
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "PRICE_BELOW", "threshold_value": 9999})
    result = client.post("/alerts/check-now", headers=headers)
    assert result.status_code == 200
    assert result.json()["triggered"] == 2
    assert client.get("/notifications/unread-count", headers=headers).json()["unread_count"] == 2


def test_rsi_signal_and_volume_triggers() -> None:
    headers = login()
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "RSI_ABOVE", "threshold_value": 1})
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "VOLUME_SPIKE", "threshold_value": 0.1})
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "SIGNAL_CHANGED", "condition": {"previous_signal": "HOLD"}})
    result = client.post("/alerts/check-now", headers=headers)
    assert result.json()["triggered"] >= 2
    assert any(event["alert_type"] in {"RSI_ABOVE", "VOLUME_SPIKE", "SIGNAL_CHANGED"} for event in result.json()["events"])


def test_notification_mark_read_delete_and_daily_summary() -> None:
    headers = login()
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "PRICE_ABOVE", "threshold_value": 1})
    client.post("/alerts/check-now", headers=headers)
    notification = client.get("/notifications", headers=headers).json()[0]
    read = client.post(f"/notifications/{notification['id']}/read", headers=headers)
    summary = client.post("/notifications/daily-summary/preview", headers=headers)
    deleted = client.delete(f"/notifications/{notification['id']}", headers=headers)
    assert read.json()["is_read"] is True
    assert summary.json()["triggered_alerts"]
    assert deleted.json()["status"] == "deleted"


def test_admin_alerts_summary() -> None:
    headers = login()
    client.post("/alerts", headers=headers, json={"symbol": "THYAO", "alert_type": "PRICE_ABOVE", "threshold_value": 1})
    client.post("/alerts/check-now", headers=headers)
    admin_headers = login(role="ADMIN")
    summary = client.get("/admin/alerts/summary", headers=admin_headers)
    recent = client.get("/admin/alerts/recent-events", headers=admin_headers)
    notif = client.get("/admin/notifications/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["total_alerts"] >= 1
    assert recent.json()
    assert notif.json()["total_notifications"] >= 1
