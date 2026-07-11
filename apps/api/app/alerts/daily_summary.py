from __future__ import annotations

from app.state import alert_events, notifications


class DailySummaryService:
    def preview(self, user_id: int) -> dict:
        recent_events = [event for event in alert_events if event["user_id"] == user_id][:5]
        unread = [item for item in notifications if item["user_id"] == user_id and not item["is_read"]]
        return {
            "title": "Günlük özet önizlemesi",
            "triggered_alerts": recent_events,
            "unread_notifications": len(unread),
            "paper_trading_summary": "Paper trading PnL özeti demo modda hesaplanır.",
            "disclaimer": "Bu özet yatırım tavsiyesi değildir.",
        }
