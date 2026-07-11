from __future__ import annotations

from datetime import datetime
from typing import Any

from app.alerts.alert_rules import safe_message
from app.alerts.notification_service import NotificationService
from app.alerts.schemas import NotificationCreate
from app.state import alert_events, alerts


class AlertEngine:
    def __init__(self, market_data, analysis) -> None:
        self.market_data = market_data
        self.analysis = analysis
        self.notifications = NotificationService()

    def check_user_alerts(self, user_id: int) -> dict[str, Any]:
        active = [item for item in alerts if item["user_id"] == user_id and item.get("is_active", True)]
        events = []
        for alert in active:
            event = self._check_one(alert)
            if event:
                events.append(event)
        return {"checked": len(active), "triggered": len(events), "events": events}

    def check_all(self) -> dict[str, Any]:
        active = [item for item in alerts if item.get("is_active", True)]
        events = []
        for alert in active:
            event = self._check_one(alert)
            if event:
                events.append(event)
        return {"checked": len(active), "triggered": len(events), "events": events}

    def _check_one(self, alert: dict[str, Any]) -> dict[str, Any] | None:
        symbol = alert["symbol"]
        quote = self.market_data.get_latest_quote(symbol)
        signal = self.analysis.get_signal(symbol)
        indicators = self.analysis.get_indicators(symbol)
        latest_indicator = indicators[-1] if indicators else {}
        levels = self.market_data.analysis_rows(symbol)[-30:]
        recent_support = min(float(row["low"]) for row in levels) if levels else None
        recent_resistance = max(float(row["high"]) for row in levels) if levels else None
        threshold = alert.get("threshold_value")
        alert_type = alert["alert_type"]
        triggered = None

        if alert_type == "PRICE_ABOVE" and threshold is not None and quote.price >= threshold:
            triggered = quote.price
        elif alert_type == "PRICE_BELOW" and threshold is not None and quote.price <= threshold:
            triggered = quote.price
        elif alert_type == "RSI_ABOVE" and latest_indicator.get("rsi14") is not None and latest_indicator["rsi14"] >= (threshold or 70):
            triggered = latest_indicator["rsi14"]
        elif alert_type == "RSI_BELOW" and latest_indicator.get("rsi14") is not None and latest_indicator["rsi14"] <= (threshold or 30):
            triggered = latest_indicator["rsi14"]
        elif alert_type == "VOLUME_SPIKE" and latest_indicator.get("volume_ratio") is not None and latest_indicator["volume_ratio"] >= (threshold or 2):
            triggered = latest_indicator["volume_ratio"]
        elif alert_type == "BUY_SIGNAL" and signal["signal"] == "BUY":
            triggered = "BUY"
        elif alert_type == "SELL_SIGNAL" and signal["signal"] == "SELL":
            triggered = "SELL"
        elif alert_type == "HOLD_SIGNAL" and signal["signal"] == "HOLD":
            triggered = "HOLD"
        elif alert_type == "HIGH_RISK_SIGNAL" and signal["risk"] == "HIGH":
            triggered = "HIGH"
        elif alert_type == "SIGNAL_CHANGED" and alert.get("condition", {}).get("previous_signal") not in {None, signal["signal"]}:
            triggered = signal["signal"]
        elif alert_type == "SUPPORT_BROKEN" and recent_support is not None and quote.price < recent_support:
            triggered = quote.price
        elif alert_type == "RESISTANCE_BROKEN" and recent_resistance is not None and quote.price > recent_resistance:
            triggered = quote.price
        elif alert_type == "MACD_BULLISH_CROSS" and latest_indicator.get("macd_histogram", 0) > 0:
            triggered = latest_indicator.get("macd_histogram")
        elif alert_type == "MACD_BEARISH_CROSS" and latest_indicator.get("macd_histogram", 0) < 0:
            triggered = latest_indicator.get("macd_histogram")

        if triggered is None:
            return None

        now = datetime.now().isoformat()
        message = safe_message(symbol, alert_type, triggered, threshold)
        
        provider = getattr(quote, "provider", "mock")
        source = getattr(quote, "source", "mock")
        data_timestamp = quote.timestamp.isoformat()
        
        if alert_type in {"BUY_SIGNAL", "SELL_SIGNAL", "HOLD_SIGNAL", "HIGH_RISK_SIGNAL", "SIGNAL_CHANGED"}:
            provider = signal.get("provider", provider)
            source = signal.get("source", source)
            data_timestamp = signal.get("data_timestamp", data_timestamp)

        event = {
            "id": max((item["id"] for item in alert_events), default=0) + 1,
            "alert_id": alert["id"],
            "user_id": alert["user_id"],
            "symbol": symbol,
            "alert_type": alert_type,
            "message": message,
            "triggered_value": triggered,
            "threshold_value": threshold,
            "data_timestamp": data_timestamp,
            "provider": provider,
            "source": source,
            "created_at": now,
            "is_read": False,
        }
        alert_events.insert(0, event)
        alert["last_triggered_at"] = now
        if alert.get("trigger_once", True):
            alert["is_active"] = False
        self.notifications.create(
            NotificationCreate(
                user_id=alert["user_id"],
                title=f"{symbol} alarmı tetiklendi",
                message=message,
                type="ALERT",
                severity="WARNING" if alert_type in {"HIGH_RISK_SIGNAL", "SUPPORT_BROKEN"} else "INFO",
                related_symbol=symbol,
                related_alert_id=alert["id"],
            )
        )
        return event
