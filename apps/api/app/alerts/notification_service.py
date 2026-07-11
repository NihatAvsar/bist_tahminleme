from __future__ import annotations

from datetime import datetime
from typing import Any

from app.alerts.exceptions import NotificationNotFoundError
from app.alerts.notification_channels import InAppNotificationChannel
from app.alerts.schemas import NotificationCreate
from app.state import notifications


class NotificationService:
    def __init__(self) -> None:
        self.channel = InAppNotificationChannel()

    def create(self, payload: NotificationCreate, user: dict[str, Any] | None = None) -> dict[str, Any]:
        now = datetime.now().isoformat()
        notification = {
            "id": max((item["id"] for item in notifications), default=0) + 1,
            **payload.model_dump(),
            "is_read": False,
            "created_at": now,
        }
        notifications.insert(0, notification)
        return self.channel.send(user or {"id": payload.user_id}, notification)

    def list_for_user(self, user_id: int) -> list[dict[str, Any]]:
        return [item for item in notifications if item["user_id"] == user_id]

    def unread_count(self, user_id: int) -> dict[str, int]:
        return {"unread_count": sum(1 for item in notifications if item["user_id"] == user_id and not item["is_read"])}

    def mark_read(self, user_id: int, notification_id: int) -> dict[str, Any]:
        item = next((row for row in notifications if row["id"] == notification_id and row["user_id"] == user_id), None)
        if item is None:
            raise NotificationNotFoundError("Bildirim bulunamadı")
        item["is_read"] = True
        return item

    def read_all(self, user_id: int) -> dict[str, int]:
        count = 0
        for item in notifications:
            if item["user_id"] == user_id and not item["is_read"]:
                item["is_read"] = True
                count += 1
        return {"marked_read": count}

    def delete(self, user_id: int, notification_id: int) -> dict[str, Any]:
        index = next((index for index, row in enumerate(notifications) if row["id"] == notification_id and row["user_id"] == user_id), None)
        if index is None:
            raise NotificationNotFoundError("Bildirim bulunamadı")
        removed = notifications.pop(index)
        return {"status": "deleted", "id": removed["id"]}
