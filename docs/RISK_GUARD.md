# RiskGuard

`RiskGuardService` her sanal emirden önce çalışır.

Kontroller:

- Bakiye yeterli mi?
- Tek pozisyon maksimum portföy oranını aşıyor mu?
- Günlük maksimum zarar limiti aşıldı mı?
- Veri kalitesi düşük mü?
- Sinyal confidence minimum eşik altında mı?
- Risk seviyesi `HIGH` mı?
- Aynı sembolde aşırı pozisyon artırılıyor mu?
- Maksimum açık pozisyon sayısı aşılır mı?

Varsayılan ayarlar:

- `MAX_POSITION_PERCENT=0.20`
- `MAX_DAILY_LOSS_PERCENT=0.03`
- `MAX_OPEN_POSITIONS=10`
- `MIN_SIGNAL_CONFIDENCE=0.55`
- `BLOCK_HIGH_RISK_TRADES=true`

Risk response formatı:

```json
{
  "allowed": false,
  "reason": "Bu emir maksimum pozisyon büyüklüğü limitini aşıyor.",
  "warnings": ["Sinyal güven skoru düşük."]
}
```
