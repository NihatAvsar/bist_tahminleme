class AlertError(Exception):
    pass


class AlertNotFoundError(AlertError):
    pass


class NotificationNotFoundError(AlertError):
    pass
