from datetime import datetime
from typing import Any
from sqlalchemy import select, desc
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.db.models import JobHistory

class ProviderHealthService:
    def __init__(self, provider: Any = None) -> None:
        self.provider = provider

    def get_health_status(self) -> dict[str, Any]:
        settings = get_settings()
        selected_provider = settings.data_provider.lower().strip()
        
        # 1. Config var mı ve API URL dolu mu kontrolü
        is_configured = True
        if selected_provider == "real":
            if not settings.real_data_api_base_url or not settings.real_data_api_base_url.strip():
                is_configured = False
            # API key kontrolü
            has_api_key = bool(settings.real_data_api_key and settings.real_data_api_key.strip())
        else:
            has_api_key = True

        # 2. Son job geçmişinden başarılı/hatalı işlem metriklerini ve sync zamanlarını bulma
        last_successful_request_at = None
        last_error = None
        last_ohlcv_sync_at = None
        last_quote_refresh_at = None
        last_signal_generation_at = None
        using_cache_fallback = False

        try:
            with SessionLocal() as session:
                # Son başarılı sync job'ı bul
                success_job = session.scalars(
                    select(JobHistory)
                    .where(JobHistory.status == "SUCCESS")
                    .order_by(desc(JobHistory.finished_at))
                    .limit(1)
                ).first()
                if success_job:
                    last_successful_request_at = success_job.finished_at.isoformat()

                # Son hata alan job'ı bul
                failed_job = session.scalars(
                    select(JobHistory)
                    .where(JobHistory.status == "FAILED")
                    .order_by(desc(JobHistory.started_at))
                    .limit(1)
                ).first()
                if failed_job:
                    # En son hata mesajını al
                    if failed_job.errors:
                        last_error = failed_job.errors[0] if isinstance(failed_job.errors, list) else str(failed_job.errors)
                    else:
                        last_error = f"{failed_job.job_type} işi hata verdi."

                # İşlem tiplerine göre son sync zamanlarını bul
                ohlcv_job = session.scalars(
                    select(JobHistory)
                    .where(JobHistory.job_type == "sync_ohlcv", JobHistory.status == "SUCCESS")
                    .order_by(desc(JobHistory.finished_at))
                ).first()
                if ohlcv_job:
                    last_ohlcv_sync_at = ohlcv_job.finished_at.isoformat()

                quote_job = session.scalars(
                    select(JobHistory)
                    .where(JobHistory.job_type == "refresh_quotes", JobHistory.status == "SUCCESS")
                    .order_by(desc(JobHistory.finished_at))
                ).first()
                if quote_job:
                    last_quote_refresh_at = quote_job.finished_at.isoformat()

                signal_job = session.scalars(
                    select(JobHistory)
                    .where(JobHistory.job_type == "generate_signals", JobHistory.status == "SUCCESS")
                    .order_by(desc(JobHistory.finished_at))
                ).first()
                if signal_job:
                    last_signal_generation_at = signal_job.finished_at.isoformat()

        except Exception as exc:
            # DB hatası durumunda fallback
            last_error = f"Veritabanı bağlantı hatası: {exc}"
            using_cache_fallback = True

        # 3. Provider nesnesi üzerinden ek sağlık/durum bilgileri edinme
        rate_limit_remaining = 60
        is_delayed = getattr(self.provider, "is_delayed", True)
        delay_minutes = getattr(self.provider, "delay_minutes", 15)
        real_provider_name = getattr(self.provider, "real_provider", "custom")
        provider_name = selected_provider

        if self.provider is not None and hasattr(self.provider, "get_provider_status"):
            try:
                status_info = self.provider.get_provider_status()
                if status_info:
                    rate_limit_remaining = status_info.get("rate_limit_remaining", rate_limit_remaining)
                    is_delayed = status_info.get("is_delayed", is_delayed)
                    delay_minutes = status_info.get("delay_minutes", delay_minutes)
                    real_provider_name = status_info.get("real_provider", real_provider_name)
                    if status_info.get("last_error"):
                        last_error = status_info["last_error"]
                    if status_info.get("last_successful_request_at"):
                        last_successful_request_at = status_info["last_successful_request_at"]
            except Exception:
                pass

        is_healthy = (last_error is None) and is_configured

        return {
            "is_healthy": is_healthy,
            "is_configured": is_configured,
            "provider": provider_name,
            "real_provider": real_provider_name,
            "last_successful_request_at": last_successful_request_at,
            "last_error": last_error,
            "using_cache_fallback": using_cache_fallback,
            "rate_limit_remaining": rate_limit_remaining,
            "is_delayed": is_delayed,
            "delay_minutes": delay_minutes,
            "last_ohlcv_sync_at": last_ohlcv_sync_at,
            "last_quote_refresh_at": last_quote_refresh_at,
            "last_signal_generation_at": last_signal_generation_at,
            "api_key_status": "configured" if has_api_key else "missing",
        }
