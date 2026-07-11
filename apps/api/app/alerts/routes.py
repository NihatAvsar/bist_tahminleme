from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.alerts.alert_engine import AlertEngine
from app.alerts.alert_service import AlertService
from app.alerts.daily_summary import DailySummaryService
from app.alerts.exceptions import AlertNotFoundError, NotificationNotFoundError
from app.alerts.notification_service import NotificationService
from app.alerts.schemas import AlertCreate, AlertUpdate
from app.auth.dependencies import CurrentUser, get_current_user
from app.state import alert_events


def create_alerts_router(market_data, analysis) -> APIRouter:
    router = APIRouter(tags=["alerts"])
    service = AlertService()
    engine = AlertEngine(market_data, analysis)
    notifications = NotificationService()
    daily = DailySummaryService()

    def map_error(exc: Exception) -> HTTPException:
        if isinstance(exc, (AlertNotFoundError, NotificationNotFoundError)):
            return HTTPException(status_code=404, detail=str(exc))
        return HTTPException(status_code=400, detail=str(exc))

    @router.get("/alerts")
    def list_alerts(current_user: CurrentUser = Depends(get_current_user)):
        return service.list_alerts(current_user.id)

    @router.post("/alerts", status_code=201)
    def create_alert(payload: AlertCreate, current_user: CurrentUser = Depends(get_current_user)):
        return service.create(current_user.id, payload)

    @router.get("/alerts/{alert_id}")
    def get_alert(alert_id: int, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return service.get(current_user.id, alert_id)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.put("/alerts/{alert_id}")
    def update_alert(alert_id: int, payload: AlertUpdate, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return service.update(current_user.id, alert_id, payload)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.delete("/alerts/{alert_id}")
    def delete_alert(alert_id: int, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return service.delete(current_user.id, alert_id)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.post("/alerts/{alert_id}/toggle")
    def toggle_alert(alert_id: int, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return service.toggle(current_user.id, alert_id)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.get("/alerts/events")
    def events(current_user: CurrentUser = Depends(get_current_user)):
        return [event for event in alert_events if event["user_id"] == current_user.id]

    @router.post("/alerts/check-now")
    def check_now(current_user: CurrentUser = Depends(get_current_user)):
        return engine.check_user_alerts(current_user.id)

    @router.get("/notifications")
    def list_notifications(current_user: CurrentUser = Depends(get_current_user)):
        return notifications.list_for_user(current_user.id)

    @router.get("/notifications/unread-count")
    def unread_count(current_user: CurrentUser = Depends(get_current_user)):
        return notifications.unread_count(current_user.id)

    @router.post("/notifications/{notification_id}/read")
    def mark_read(notification_id: int, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return notifications.mark_read(current_user.id, notification_id)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.post("/notifications/read-all")
    def read_all(current_user: CurrentUser = Depends(get_current_user)):
        return notifications.read_all(current_user.id)

    @router.delete("/notifications/{notification_id}")
    def delete_notification(notification_id: int, current_user: CurrentUser = Depends(get_current_user)):
        try:
            return notifications.delete(current_user.id, notification_id)
        except Exception as exc:
            raise map_error(exc) from exc

    @router.post("/notifications/daily-summary/preview")
    def daily_summary_preview(current_user: CurrentUser = Depends(get_current_user)):
        return daily.preview(current_user.id)

    return router
