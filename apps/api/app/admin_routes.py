from __future__ import annotations

import logging
import time
from contextlib import contextmanager
from datetime import datetime, date as dt_date
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth.dependencies import CurrentUser, require_admin
from app.auth.store import public_user, users
from app.alerts.alert_engine import AlertEngine
from app.core.config import get_settings
from app.state import alert_events, alerts, notifications
from app.db.session import SessionLocal
from app.db.models import JobHistory

logger = logging.getLogger("bist-pusula.admin")


@contextmanager
def log_job(job_type: str, user_id: int | None = None, provider: str | None = None):
    session = SessionLocal()
    job = JobHistory(
        job_type=job_type,
        status="RUNNING",
        started_at=datetime.utcnow(),
        triggered_by_user_id=user_id,
        provider=provider,
        inserted_count=0,
        updated_count=0,
        skipped_count=0,
        error_count=0,
        warnings=[],
        errors=[],
        metadata_={},
    )
    session.add(job)
    session.commit()
    session.refresh(job)
    start_time = time.perf_counter()
    try:
        yield job, session
        job.status = "SUCCESS"
    except Exception as exc:
        job.status = "FAILED"
        job.error_count = 1
        job.errors = [str(exc)]
        raise exc
    finally:
        end_time = time.perf_counter()
        job.finished_at = datetime.utcnow()
        job.duration_ms = int((end_time - start_time) * 1000)
        session.commit()
        session.close()


class SyncOHLCVRequest(BaseModel):
    symbol: str
    interval: str = "1d"
    start_date: dt_date | None = None
    end_date: dt_date | None = None


class SyncAllDailyRequest(BaseModel):
    start_date: dt_date | None = None
    end_date: dt_date | None = None


def create_admin_router(market_data, provider, analysis, ingestion=None) -> APIRouter:
    router = APIRouter(prefix="/admin", tags=["admin"])
    alert_engine = AlertEngine(market_data, analysis)

    @router.get("/users")
    def admin_users(_: CurrentUser = Depends(require_admin)) -> list[dict[str, Any]]:
        return [public_user(user) for user in users.values()]

    @router.get("/system/health")
    def system_health(_: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        settings = get_settings()
        return {
            "status": "healthy",
            "environment": settings.app_env,
            "real_trading": "disabled",
            "paper_trading_enabled": settings.paper_trading_enabled,
            "kill_switch": settings.trading_kill_switch,
        }

    @router.get("/data-provider/status")
    def data_provider_status(_: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Provider konfigürasyon durumunu döndürür.
        """
        from app.services.provider_health_service import ProviderHealthService
        health_service = ProviderHealthService(provider)
        status = health_service.get_health_status()
        
        # Masking API Base URL
        settings = get_settings()
        raw_url = settings.real_data_api_base_url
        if raw_url:
            from urllib.parse import urlparse
            try:
                parsed = urlparse(raw_url)
                masked_url = f"{parsed.scheme}://{parsed.netloc}/****"
            except Exception:
                masked_url = "****"
        else:
            masked_url = "—"
            
        status["api_base_url"] = masked_url
        status["configured"] = status["is_configured"]
        status["adapter"] = getattr(provider, "__class__", None).__name__ if provider else None
        
        # UI'a ek uyumluluk alanları
        status["data_provider_config"] = settings.data_provider
        status["real_data_provider_config"] = settings.real_data_provider
        status["market_timezone"] = settings.market_timezone
        status["symbols"] = len(market_data.get_symbols(active_only=True)) if market_data else 0

        return status

    @router.post("/data-provider/test-connection")
    def test_provider_connection(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Seçili provider'ın bağlantısını test eder.
        """
        from app.data_providers.real_market_provider import RealMarketDataProvider
        from app.data_providers.mock_provider import MockDataProvider

        now_str = datetime.utcnow().isoformat()
        provider_name = provider.provider_name if provider else "unknown"
        real_provider = getattr(provider, "real_provider", None)

        with log_job("test_connection", user_id=current_user.id, provider=provider_name) as (job, session):
            # Mock provider — her zaman sağlıklı
            if isinstance(provider, MockDataProvider):
                res = {
                    "provider": "mock",
                    "real_provider": None,
                    "is_configured": True,
                    "is_healthy": True,
                    "message": "Mock provider her zaman kullanılabilir (gerçek API bağlantısı yok).",
                    "last_error": None,
                    "tested_at": now_str,
                }
                job.metadata_ = res
                return res

            # Real provider — gerçek bağlantı testi
            if isinstance(provider, RealMarketDataProvider):
                try:
                    result = provider.test_connection()
                    is_healthy = result.get("healthy", False)
                    res = {
                        "provider": provider_name,
                        "real_provider": real_provider,
                        "is_configured": True,
                        "is_healthy": is_healthy,
                        "message": result.get("message", "Bağlantı test edildi."),
                        "last_error": None if is_healthy else result.get("message"),
                        "tested_at": now_str,
                        "details": {k: v for k, v in result.items() if k not in ("healthy", "message")},
                    }
                    if not is_healthy:
                        job.status = "FAILED"
                        job.errors = [result.get("message", "Bağlantı testi başarısız")]
                    job.metadata_ = res
                    return res
                except Exception as exc:
                    logger.warning(
                        "Provider bağlantı testi başarısız provider=%s hata=%s",
                        real_provider,
                        exc,
                    )
                    res = {
                        "provider": provider_name,
                        "real_provider": real_provider,
                        "is_configured": True,
                        "is_healthy": False,
                        "message": "Bağlantı testi başarısız.",
                        "last_error": str(exc),
                        "tested_at": now_str,
                    }
                    job.status = "FAILED"
                    job.errors = [str(exc)]
                    job.metadata_ = res
                    return res

            # Diğer provider'lar (csv, external)
            try:
                symbols = market_data.get_symbols()
                res = {
                    "provider": provider_name,
                    "real_provider": None,
                    "is_configured": True,
                    "is_healthy": len(symbols) > 0,
                    "message": f"{len(symbols)} sembol yüklendi." if symbols else "Sembol bulunamadı.",
                    "last_error": None,
                    "tested_at": now_str,
                }
                job.metadata_ = res
                return res
            except Exception as exc:
                res = {
                    "provider": provider_name,
                    "real_provider": None,
                    "is_configured": False,
                    "is_healthy": False,
                    "message": "Provider test başarısız.",
                    "last_error": str(exc),
                    "tested_at": now_str,
                }
                job.status = "FAILED"
                job.errors = [str(exc)]
                job.metadata_ = res
                return res

    @router.post("/data-provider/sync-symbols")
    def sync_provider_symbols(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Sağlayıcıdaki sembol listesini yerel veritabanı ile senkronize eder.
        """
        if ingestion is None:
            raise HTTPException(status_code=501, detail="Ingestion service is not initialized.")
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("sync_symbols", user_id=current_user.id, provider=provider_name) as (job, session):
            try:
                res = ingestion.sync_symbols()
                job.inserted_count = res.get("symbol_count", 0)
                if res.get("warning"):
                    job.warnings = [res["warning"]]
                job.metadata_ = res
                return res
            except Exception as exc:
                logger.exception("Symbol sync failed")
                raise HTTPException(status_code=500, detail=str(exc))

    @router.post("/data-provider/sync-ohlcv")
    def sync_provider_ohlcv(
        payload: SyncOHLCVRequest,
        current_user: CurrentUser = Depends(require_admin),
    ) -> dict[str, Any]:
        """
        Belirli bir sembolün OHLCV bar verilerini sağlayıcıdan çekip veritabanına kaydeder.
        """
        if ingestion is None:
            raise HTTPException(status_code=501, detail="Ingestion service is not initialized.")
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("sync_ohlcv", user_id=current_user.id, provider=provider_name) as (job, session):
            try:
                res = ingestion.sync_symbol_ohlcv(
                    symbol=payload.symbol,
                    interval=payload.interval,
                    start_date=payload.start_date,
                    end_date=payload.end_date,
                )
                job.inserted_count = res.get("inserted", 0)
                job.updated_count = res.get("updated", 0)
                job.error_count = res.get("invalid_rows", 0)
                if res.get("warnings"):
                    job.warnings = res["warnings"]
                if res.get("errors"):
                    job.errors = res["errors"]
                job.metadata_ = {"symbol": payload.symbol, "interval": payload.interval}
                return res
            except Exception as exc:
                logger.exception("OHLCV sync failed symbol=%s", payload.symbol)
                raise HTTPException(status_code=500, detail=str(exc))

    @router.post("/data-provider/sync-all-daily")
    def sync_provider_all_daily(
        payload: SyncAllDailyRequest,
        current_user: CurrentUser = Depends(require_admin),
    ) -> dict[str, Any]:
        """
        Tüm aktif sembollerin günlük bar verilerini senkronize eder.
        """
        if ingestion is None:
            raise HTTPException(status_code=501, detail="Ingestion service is not initialized.")
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("sync_all_daily", user_id=current_user.id, provider=provider_name) as (job, session):
            try:
                res = ingestion.sync_all_symbols(
                    interval="1d",
                    start_date=payload.start_date,
                    end_date=payload.end_date,
                )
                job.inserted_count = res.get("synced_symbols", 0)
                job.error_count = res.get("failed_symbols", 0)
                if res.get("failures"):
                    job.errors = [f"{item['symbol']}: {item['error']}" for item in res["failures"]]
                job.metadata_ = {"interval": "1d"}
                return res
            except Exception as exc:
                logger.exception("All daily sync failed")
                raise HTTPException(status_code=500, detail=str(exc))

    @router.post("/data-provider/refresh-quotes")
    def refresh_provider_quotes(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Tüm aktif sembollerin anlık fiyatlarını sağlayıcıdan günceller ve cache'i yeniler.
        """
        if ingestion is None:
            raise HTTPException(status_code=501, detail="Ingestion service is not initialized.")
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("refresh_quotes", user_id=current_user.id, provider=provider_name) as (job, session):
            try:
                refreshed = []
                failures = []
                symbols = market_data.get_symbols(active_only=True)
                for item in symbols:
                    try:
                        res = ingestion.refresh_latest_quote(item.symbol)
                        refreshed.append({"symbol": item.symbol, "price": res.get("price")})
                    except Exception as exc:
                        logger.warning("Quote refresh failed for %s error=%s", item.symbol, exc)
                        failures.append({"symbol": item.symbol, "error": str(exc)})
                
                try:
                    ingestion.refresh_market_overview()
                except Exception as exc:
                    logger.warning("Market overview refresh failed error=%s", exc)

                job.inserted_count = len(refreshed)
                job.error_count = len(failures)
                if failures:
                    job.errors = [f"{item['symbol']}: {item['error']}" for item in failures]
                
                res_dict = {
                    "success": True,
                    "refreshed_count": len(refreshed),
                    "failed_count": len(failures),
                    "refreshed": refreshed,
                    "failures": failures,
                }
                job.metadata_ = {"refreshed_count": len(refreshed), "failed_count": len(failures)}
                return res_dict
            except Exception as exc:
                logger.exception("Refresh quotes failed")
                raise HTTPException(status_code=500, detail=str(exc))

    @router.post("/jobs/recalculate-indicators")
    def run_recalculate_indicators(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Sembollerin teknik göstergelerini yeniden hesaplar.
        """
        from app.services.scheduler_service import SchedulerService
        scheduler = SchedulerService(ingestion, market_data, analysis)
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("recalculate_indicators", user_id=current_user.id, provider=provider_name) as (job, session):
            res = scheduler.recalculate_indicators()
            job.inserted_count = res.get("processed", 0)
            job.metadata_ = res
            return res

    @router.post("/jobs/generate-signals")
    def run_generate_signals(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Tüm aktif semboller için model sinyallerini yeniden hesaplar.
        """
        from app.services.scheduler_service import SchedulerService
        scheduler = SchedulerService(ingestion, market_data, analysis)
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("generate_signals", user_id=current_user.id, provider=provider_name) as (job, session):
            res = scheduler.generate_signals()
            job.inserted_count = res.get("processed", 0)
            job.metadata_ = res
            return res

    @router.post("/jobs/check-alerts")
    def check_alerts_job(current_user: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        """
        Tüm aktif alarmları tetiklenme koşullarına göre kontrol eder.
        """
        provider_name = provider.provider_name if provider else "unknown"
        with log_job("check_alerts", user_id=current_user.id, provider=provider_name) as (job, session):
            res = alert_engine.check_all()
            job.inserted_count = res.get("triggered", 0)
            job.metadata_ = res
            return res

    @router.get("/jobs")
    def jobs(_: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        return {
            "available": ["sync-market-data", "generate-signals", "recalculate-indicators"],
            "last_signal_sample": analysis.signal_history(limit=5),
        }

    @router.get("/jobs/history")
    def get_jobs_history(_: CurrentUser = Depends(require_admin)) -> list[dict[str, Any]]:
        """
        Job history loglarını listeler.
        """
        from sqlalchemy import select, desc
        with SessionLocal() as session:
            jobs_list = session.scalars(
                select(JobHistory).order_by(desc(JobHistory.started_at)).limit(10)
            ).all()
            return [
                {
                    "id": j.id,
                    "job_type": j.job_type,
                    "status": j.status,
                    "started_at": j.started_at.isoformat(),
                    "finished_at": j.finished_at.isoformat() if j.finished_at else None,
                    "duration_ms": j.duration_ms,
                    "triggered_by_user_id": j.triggered_by_user_id,
                    "provider": j.provider,
                    "inserted_count": j.inserted_count,
                    "updated_count": j.updated_count,
                    "skipped_count": j.skipped_count,
                    "error_count": j.error_count,
                    "warnings": j.warnings,
                    "errors": j.errors,
                    "metadata": j.metadata_,
                }
                for j in jobs_list
            ]

    @router.get("/alerts/summary")
    def alerts_summary(_: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        by_symbol: dict[str, int] = {}
        for alert in alerts:
            by_symbol[alert["symbol"]] = by_symbol.get(alert["symbol"], 0) + 1
        return {
            "total_alerts": len(alerts),
            "active_alerts": sum(1 for item in alerts if item.get("is_active", True)),
            "triggered_today": len(alert_events),
            "top_symbols": sorted(by_symbol.items(), key=lambda item: item[1], reverse=True)[:5],
            "notification_health": "in_app_ok_placeholders_email_telegram",
        }

    @router.get("/alerts/recent-events")
    def recent_alert_events(_: CurrentUser = Depends(require_admin)) -> list[dict[str, Any]]:
        return alert_events[:20]

    @router.get("/notifications/summary")
    def notifications_summary(_: CurrentUser = Depends(require_admin)) -> dict[str, Any]:
        return {
            "total_notifications": len(notifications),
            "unread_notifications": sum(1 for item in notifications if not item["is_read"]),
            "channels": {"in_app": "enabled", "email": "placeholder", "telegram": "placeholder"},
        }

    return router
