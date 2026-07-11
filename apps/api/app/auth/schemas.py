from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator


def validate_password_strength(value: str) -> str:
    if len(value) < 8 or not re.search(r"[A-ZÇĞİÖŞÜ]", value) or not re.search(r"\d", value):
        raise ValueError("Şifre en az 8 karakter, 1 büyük harf ve 1 rakam içermelidir.")
    return value


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str = Field(min_length=2, max_length=120)

    _password = field_validator("password")(validate_password_strength)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            raise ValueError("Geçerli bir email giriniz.")
        return value


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=1)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            raise ValueError("Geçerli bir email giriniz.")
        return value


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

    _new_password = field_validator("new_password")(validate_password_strength)


class UserSettingsUpdate(BaseModel):
    theme: Literal["dark", "light", "system"] = "dark"
    default_timeframe: str = Field(default="1D", pattern=r"^[0-9]+[mhdwDWM]$")
    default_commission_rate: float = Field(default=0.001, ge=0, le=0.05)
    default_slippage_rate: float = Field(default=0.0005, ge=0, le=0.05)
    risk_profile: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    paper_trading_enabled: bool = True
    notification_preferences: dict = Field(default_factory=dict)
