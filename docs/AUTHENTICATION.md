# Authentication

MVP auth sistemi email + password ile çalışır.

Endpointler:

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`
- `POST /auth/refresh`
- `POST /auth/change-password`

Hazır demo kullanıcı yüklenmez. Kullanıcılar `POST /auth/register` endpoint'iyle oluşturulur.

Password düz metin saklanmaz; PBKDF2-SHA256 hash kullanılır. Access token kısa süreli, refresh token daha uzun sürelidir.
