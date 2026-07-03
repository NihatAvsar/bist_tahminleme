# Hibrit Sinyal Motoru

Akış:

1. `MarketDataService` OHLCV verisini getirir.
2. Nedensel teknik indikatörler ve feature'lar hesaplanır.
3. `RuleBasedStrategy` -100…+100 skor üretir.
4. `MLStrategy` -100…+100 olasılık skoru üretir.
5. `RiskFilter` 0…100 ceza hesaplar.
6. `MarketRegime` -30…+30 düzeltme uygular.
7. `ExplanationEngine` Türkçe neden, uyarı ve geçersizleşme koşulları üretir.
8. Sonuç `SignalRepository` ile MySQL'e, bağlantı yoksa belleğe kaydedilir.

Formül:

```text
directional = 0.68 × rule_score + 0.32 × ml_score
pre_risk = directional + market_regime_adjustment
final_score = pre_risk × (1 - risk_penalty / 120)
```

- `final_score >= 35`: BUY / “AL eğilimli model sinyali”
- `final_score <= -35`: SELL / “SAT eğilimli model sinyali”
- Arası: HOLD / “TUT model sinyali”

Yüksek risk ve yeterince güçlü olmayan yön skoru HOLD'a çekilir.

Confidence; final skor gücü, rule/ML uyumu, veri kalitesi, ML güveni, rejim güveni ve risk cezasından oluşur. Sinyal kişisel tavsiye veya kesin emir değildir.

