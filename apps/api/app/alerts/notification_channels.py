from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class NotificationChannel(ABC):
    @abstractmethod
    def send(self, user: dict[str, Any], notification: dict[str, Any]) -> dict[str, Any]: ...


class InAppNotificationChannel(NotificationChannel):
    def send(self, user: dict[str, Any], notification: dict[str, Any]) -> dict[str, Any]:
        return {**notification, "channel": "in_app", "delivered": True}


class EmailNotificationChannel(NotificationChannel):
    def send(self, user: dict[str, Any], notification: dict[str, Any]) -> dict[str, Any]:
        return {**notification, "channel": "email", "delivered": False, "placeholder": True}


class TelegramNotificationChannel(NotificationChannel):
    def send(self, user: dict[str, Any], notification: dict[str, Any]) -> dict[str, Any]:
        return {**notification, "channel": "telegram", "delivered": False, "placeholder": True}
