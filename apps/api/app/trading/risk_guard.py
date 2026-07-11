from __future__ import annotations

from typing import Any

from app.core.config import get_settings
from app.state import paper_account, paper_positions
from app.trading.schemas import PaperOrderRequest, RiskCheckResult


class RiskGuardService:
    def check_order(
        self,
        payload: PaperOrderRequest,
        current_price: float,
        estimated_commission: float,
        account_summary: dict[str, Any],
    ) -> RiskCheckResult:
        settings = get_settings()
        warnings: list[str] = []
        notional = current_price * payload.quantity + estimated_commission
        equity = max(float(account_summary.get("total_equity", paper_account["cash_balance"])), 1)

        if not settings.paper_trading_enabled:
            return RiskCheckResult(allowed=False, reason="Paper trading bu ortamda kapalı.", warnings=warnings)
        if payload.signal_confidence is not None and payload.signal_confidence < settings.min_signal_confidence:
            warnings.append("Sinyal güven skoru düşük.")
            return RiskCheckResult(allowed=False, reason="Sinyal güven skoru minimum eşiğin altında.", warnings=warnings)
        if payload.signal_risk == "HIGH":
            warnings.append("Sinyal risk seviyesi HIGH.")
            if settings.block_high_risk_trades:
                return RiskCheckResult(allowed=False, reason="Risk seviyesi HIGH olan işlemler bu yapılandırmada engelleniyor.", warnings=warnings)
        if payload.data_quality_score is not None and payload.data_quality_score < 0.6:
            warnings.append("Hisse veri kalitesi düşük.")

        daily_loss = (float(account_summary.get("total_equity", equity)) / float(paper_account["initial_cash"]) - 1)
        if daily_loss <= -settings.max_daily_loss_percent:
            return RiskCheckResult(allowed=False, reason="Günlük maksimum zarar limiti aşıldı.", warnings=warnings)

        if payload.side == "BUY":
            if notional > float(paper_account["cash_balance"]):
                return RiskCheckResult(allowed=False, reason="Sanal bakiye yetersiz", warnings=warnings)
            current_position_value = 0.0
            if payload.symbol in paper_positions:
                current_position_value = float(paper_positions[payload.symbol].get("market_value", 0))
            if (current_position_value + notional) / equity > settings.max_position_percent:
                return RiskCheckResult(
                    allowed=False,
                    reason="Bu emir maksimum pozisyon büyüklüğü limitini aşıyor.",
                    warnings=warnings,
                )
            if payload.symbol not in paper_positions and len(paper_positions) >= settings.max_open_positions:
                return RiskCheckResult(allowed=False, reason="Maksimum açık pozisyon sayısı aşılıyor.", warnings=warnings)
            if payload.symbol in paper_positions:
                warnings.append("Aynı sembolde mevcut sanal pozisyon artırılıyor.")
        else:
            current = paper_positions.get(payload.symbol)
            if current is None or payload.quantity > int(current["quantity"]):
                return RiskCheckResult(allowed=False, reason="Satılabilir sanal pozisyon yetersiz", warnings=warnings)

        return RiskCheckResult(allowed=True, warnings=warnings)
