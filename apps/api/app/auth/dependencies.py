from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException

from app.auth.security import decode_token
from app.auth.store import public_user, users


@dataclass(frozen=True)
class CurrentUser:
    id: int
    email: str
    full_name: str
    role: str
    is_active: bool = True

    def model_dump(self) -> dict:
        return self.__dict__.copy()


def _from_authorization(authorization: str | None) -> CurrentUser | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    try:
        payload = decode_token(token, expected_type="access")
        user = users.get(int(payload["sub"]))
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Geçersiz veya süresi dolmuş token.") from exc
    if not user or not user.get("is_active"):
        raise HTTPException(status_code=401, detail="Geçersiz veya pasif kullanıcı.")
    return CurrentUser(
        id=user["id"],
        email=user["email"],
        full_name=user["full_name"],
        role=user["role"],
        is_active=user["is_active"],
    )


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    user = _from_authorization(authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="Bu endpoint için giriş yapmalısınız.")
    return user


def get_optional_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    user = _from_authorization(authorization)
    if user is not None:
        return user
    return CurrentUser(
        id=0,
        email="anonymous@local",
        full_name="Anonymous",
        role="ANONYMOUS",
        is_active=True,
    )


def require_admin(current_user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=403, detail="Admin yetkisi gerekir.")
    return current_user
