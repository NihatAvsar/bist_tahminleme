from __future__ import annotations

from datetime import datetime
from typing import Any


def _now() -> str:
    return datetime.now().isoformat()


users: dict[int, dict[str, Any]] = {}
refresh_tokens: dict[str, int] = {}
user_settings: dict[int, dict[str, Any]] = {}
login_attempts: dict[str, list[float]] = {}


def public_user(user: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in user.items() if key != "password_hash"}


def find_user_by_email(email: str) -> dict[str, Any] | None:
    normalized = email.strip().lower()
    return next((user for user in users.values() if user["email"] == normalized), None)


def next_user_id() -> int:
    return max(users, default=0) + 1


def default_settings(user_id: int) -> dict[str, Any]:
    if user_id not in user_settings:
        now = _now()
        user_settings[user_id] = {
            "id": user_id,
            "user_id": user_id,
            "theme": "dark",
            "default_timeframe": "1D",
            "default_commission_rate": 0.001,
            "default_slippage_rate": 0.0005,
            "risk_profile": "MEDIUM",
            "paper_trading_enabled": True,
            "notification_preferences": {"in_app": True, "daily_summary": False},
            "created_at": now,
            "updated_at": now,
        }
    return user_settings[user_id]
