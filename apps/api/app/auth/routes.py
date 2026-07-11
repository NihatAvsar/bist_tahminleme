from __future__ import annotations

import secrets
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from app.auth.dependencies import CurrentUser, get_current_user
from app.auth.rate_limit import check_rate_limit
from app.auth.schemas import ChangePasswordRequest, LoginRequest, RefreshRequest, RegisterRequest, UserSettingsUpdate
from app.auth.security import create_token, decode_token, hash_password, verify_password
from app.auth.store import default_settings, find_user_by_email, next_user_id, public_user, refresh_tokens, user_settings, users

router = APIRouter(tags=["auth"])


def _token_pair(user: dict[str, Any]) -> dict[str, Any]:
    access = create_token(str(user["id"]), "access", {"role": user["role"]})
    refresh_id = secrets.token_urlsafe(24)
    refresh = create_token(str(user["id"]), "refresh", {"rid": refresh_id})
    refresh_tokens[refresh_id] = user["id"]
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": public_user(user),
    }


@router.post("/auth/register", status_code=201)
def register(payload: RegisterRequest, request: Request) -> dict[str, Any]:
    check_rate_limit(request, "register", limit=3, window_seconds=600)
    if find_user_by_email(payload.email):
        raise HTTPException(status_code=409, detail="Bu email ile kayıt yapılamadı.")
    now = datetime.now().isoformat()
    user = {
        "id": next_user_id(),
        "email": payload.email,
        "password_hash": hash_password(payload.password),
        "full_name": payload.full_name,
        "role": "USER",
        "is_active": True,
        "is_verified": False,
        "created_at": now,
        "updated_at": now,
        "last_login_at": None,
    }
    users[user["id"]] = user
    default_settings(user["id"])
    return _token_pair(user)


@router.post("/auth/login")
def login(payload: LoginRequest, request: Request) -> dict[str, Any]:
    check_rate_limit(request, "login", limit=5, window_seconds=300)
    user = find_user_by_email(payload.email)
    if not user or not verify_password(payload.password, user["password_hash"]) or not user.get("is_active"):
        raise HTTPException(status_code=401, detail="Email veya şifre hatalı.")
    user["last_login_at"] = datetime.now().isoformat()
    return _token_pair(user)


@router.post("/auth/logout")
def logout(payload: RefreshRequest | None = None) -> dict[str, str]:
    if payload:
        try:
            decoded = decode_token(payload.refresh_token, expected_type="refresh")
            refresh_tokens.pop(decoded.get("rid", ""), None)
        except Exception:
            pass
    return {"status": "logged_out"}


@router.get("/auth/me")
def me(current_user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    return public_user(users[current_user.id])


@router.post("/auth/refresh")
def refresh(payload: RefreshRequest, request: Request) -> dict[str, Any]:
    check_rate_limit(request, "refresh", limit=10, window_seconds=300)
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Refresh token geçersiz.") from exc
    refresh_id = decoded.get("rid")
    user_id = refresh_tokens.get(refresh_id)
    user = users.get(int(decoded["sub"])) if user_id == int(decoded["sub"]) else None
    if not user:
        raise HTTPException(status_code=401, detail="Refresh token geçersiz.")
    return _token_pair(user)


@router.post("/auth/change-password")
def change_password(payload: ChangePasswordRequest, current_user: CurrentUser = Depends(get_current_user)) -> dict[str, str]:
    user = users[current_user.id]
    if not verify_password(payload.current_password, user["password_hash"]):
        raise HTTPException(status_code=400, detail="Mevcut şifre hatalı.")
    user["password_hash"] = hash_password(payload.new_password)
    user["updated_at"] = datetime.now().isoformat()
    return {"status": "password_changed"}


@router.get("/account")
def account(current_user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    return {"user": public_user(users[current_user.id]), "settings": default_settings(current_user.id)}


@router.get("/user-settings")
def get_user_settings(current_user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    return default_settings(current_user.id)


@router.put("/user-settings")
def update_user_settings(payload: UserSettingsUpdate, current_user: CurrentUser = Depends(get_current_user)) -> dict[str, Any]:
    settings = default_settings(current_user.id)
    settings.update(payload.model_dump(), updated_at=datetime.now().isoformat())
    user_settings[current_user.id] = settings
    return settings
