# Real Trading Safety Requirements

Gerçek trade bot bu sürümde yoktur. Gerçek emir gönderme varsayılan olarak kapalıdır.

Gelecekte gerçek trading düşünülürse minimum şartlar:

- Gerçek trade varsayılan kapalı olmalı.
- Kullanıcı açık onayı olmadan aktif edilemez.
- API key şifreli saklanmalı.
- Günlük zarar limiti zorunlu olmalı.
- Maksimum pozisyon limiti zorunlu olmalı.
- Kill switch zorunlu olmalı.
- Emir öncesi risk kontrolü zorunlu olmalı.
- Emir sonrası audit log zorunlu olmalı.
- Paper trading ve backtest geçmişi olmadan gerçek işlem açılmamalı.
- Yasal ve düzenleyici gereklilikler araştırılmadan aktif edilmemeli.

`RealBrokerPlaceholder` her durumda şu hatayı döndürür:

```text
Real trading is disabled in this version.
```
