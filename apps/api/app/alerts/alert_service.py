from __future__ import annotations

from datetime import datetime
from typing import Any

from app.alerts.alert_rules import alert_label
from app.alerts.exceptions import AlertNotFoundError
from app.alerts.schemas import AlertCreate, AlertUpdate
from app.state import alerts


class AlertService:
    def list_alerts(self, user_id: int) -> list[dict[str, Any]]:
        return [self._with_label(item) for item in alerts if item["user_id"] == user_id]

    def get(self, user_id: int, alert_id: int) -> dict[str, Any]:
        item = next((row for row in alerts if row["id"] == alert_id and row["user_id"] == user_id), None)
        if item is None:
            raise AlertNotFoundError("Alarm bulunamadı")
        return self._with_label(item)

    def create(self, user_id: int, payload: AlertCreate) -> dict[str, Any]:
        now = datetime.now().isoformat()
        item = {
            "id": max((row["id"] for row in alerts), default=0) + 1,
            "user_id": user_id,
            **payload.model_dump(),
            "last_triggered_at": None,
            "created_at": now,
            "updated_at": now,
        }
        alerts.insert(0, item)
        return self._with_label(item)

    def update(self, user_id: int, alert_id: int, payload: AlertUpdate) -> dict[str, Any]:
        item = self.get(user_id, alert_id)
        item.update(payload.model_dump(), updated_at=datetime.now().isoformat())
        stored = next(row for row in alerts if row["id"] == alert_id and row["user_id"] == user_id)
        stored.update(item)
        return self._with_label(stored)

    def delete(self, user_id: int, alert_id: int) -> dict[str, Any]:
        index = next((index for index, row in enumerate(alerts) if row["id"] == alert_id and row["user_id"] == user_id), None)
        if index is None:
            raise AlertNotFoundError("Alarm bulunamadı")
        removed = alerts.pop(index)
        return {"status": "deleted", "id": removed["id"]}

    def toggle(self, user_id: int, alert_id: int) -> dict[str, Any]:
        item = self.get(user_id, alert_id)
        stored = next(row for row in alerts if row["id"] == alert_id and row["user_id"] == user_id)
        stored["is_active"] = not item["is_active"]
        stored["updated_at"] = datetime.now().isoformat()
        return self._with_label(stored)

    def _with_label(self, item: dict[str, Any]) -> dict[str, Any]:
        return {**item, "label": alert_label(item)}
