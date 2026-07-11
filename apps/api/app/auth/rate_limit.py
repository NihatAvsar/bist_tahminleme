from __future__ import annotations

import time

from fastapi import HTTPException, Request

from app.auth.store import login_attempts


def check_rate_limit(request: Request, key: str, limit: int, window_seconds: int) -> None:
    client = request.client.host if request.client else "unknown"
    bucket = f"{key}:{client}"
    now = time.time()
    attempts = [stamp for stamp in login_attempts.get(bucket, []) if now - stamp < window_seconds]
    if len(attempts) >= limit:
        raise HTTPException(status_code=429, detail="Çok fazla deneme yapıldı. Lütfen daha sonra tekrar deneyin.")
    attempts.append(now)
    login_attempts[bucket] = attempts
