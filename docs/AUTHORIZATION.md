# Authorization

Roller:

- `USER`
- `ADMIN`

Protected endpointler Bearer JWT ister. Admin endpointlerinde `ADMIN` rolü zorunludur.

Örnek:

```http
Authorization: Bearer <access_token>
```

Yetkisiz erişim `401`, rol yetersizliği `403` döndürür.
