# Alert System

Alarm sistemi kullanıcı bazlıdır. Kullanıcı yalnızca kendi alarmlarını görebilir, güncelleyebilir, silebilir ve manuel kontrol ettirebilir.

Endpointler:

- `GET /alerts`
- `POST /alerts`
- `GET /alerts/{alert_id}`
- `PUT /alerts/{alert_id}`
- `DELETE /alerts/{alert_id}`
- `POST /alerts/{alert_id}/toggle`
- `GET /alerts/events`
- `POST /alerts/check-now`
- `POST /admin/jobs/check-alerts`

Gerçek trade bot veya otomatik emir üretimi yoktur.
