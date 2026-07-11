# Trade Journal

Trade journal sanal işlemler için not, duygu ve hata etiketi tutar.

Endpointler:

- `GET /paper-trading/journal`
- `POST /paper-trading/journal`
- `PUT /paper-trading/journal/{id}`
- `DELETE /paper-trading/journal/{id}`

Örnek hata etiketleri:

- `FOMO`
- `stop_loss_yok`
- `yüksek_risk`
- `plana_uymadım`
- `erken_sattım`
- `geç_aldım`

Journal kayıtları da audit log’a yazılır.
