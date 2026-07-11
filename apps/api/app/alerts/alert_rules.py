from __future__ import annotations

from typing import Any


def alert_label(alert: dict[str, Any]) -> str:
    symbol = alert["symbol"]
    threshold = alert.get("threshold_value")
    labels = {
        "PRICE_ABOVE": f"{symbol} fiyatı {threshold:.2f} TL üzerine çıkarsa bildir" if threshold is not None else f"{symbol} fiyat üst alarmı",
        "PRICE_BELOW": f"{symbol} fiyatı {threshold:.2f} TL altına inerse bildir" if threshold is not None else f"{symbol} fiyat alt alarmı",
        "RSI_ABOVE": f"{symbol} RSI {threshold or 70} üzerine çıkarsa bildir",
        "RSI_BELOW": f"{symbol} RSI {threshold or 30} altına inerse bildir",
        "VOLUME_SPIKE": f"{symbol} hacim artışı bildir",
        "SIGNAL_CHANGED": f"{symbol} model sinyali değişirse bildir",
        "BUY_SIGNAL": f"{symbol} BUY eğilimli sinyalde bildir",
        "SELL_SIGNAL": f"{symbol} SELL eğilimli sinyalde bildir",
        "HOLD_SIGNAL": f"{symbol} HOLD sinyalinde bildir",
        "HIGH_RISK_SIGNAL": f"{symbol} risk HIGH olursa bildir",
        "SUPPORT_BROKEN": f"{symbol} destek kırılırsa bildir",
        "RESISTANCE_BROKEN": f"{symbol} direnç aşılırsa bildir",
    }
    return labels.get(alert["alert_type"], f"{symbol} alarmı")


def safe_message(symbol: str, alert_type: str, triggered: float | str | None, threshold: float | None) -> str:
    suffix = " Bu bildirim yatırım tavsiyesi değildir."
    if alert_type == "PRICE_ABOVE":
        return f"{symbol} için belirlediğiniz {threshold:.2f} TL fiyat seviyesi aşıldı.{suffix}"
    if alert_type == "PRICE_BELOW":
        return f"{symbol} için belirlediğiniz {threshold:.2f} TL fiyat seviyesinin altına inildi.{suffix}"
    if alert_type in {"RSI_ABOVE", "RSI_BELOW"}:
        return f"{symbol} RSI değeri {triggered} seviyesine ulaştı. Bu tek başına karar sebebi değildir.{suffix}"
    if alert_type == "VOLUME_SPIKE":
        return f"{symbol} hacmi ortalamaya göre belirgin arttı. Likidite ve volatiliteyi birlikte kontrol edin.{suffix}"
    if alert_type == "HIGH_RISK_SIGNAL":
        return f"{symbol} için risk seviyesi HIGH olarak işaretlendi. Volatilite ve destek/direnç seviyelerini inceleyin.{suffix}"
    if alert_type in {"BUY_SIGNAL", "SELL_SIGNAL", "HOLD_SIGNAL", "SIGNAL_CHANGED"}:
        return f"{symbol} için model sinyali {triggered} olarak güncellendi. Lütfen risk seviyesini ve sinyal nedenlerini kontrol edin.{suffix}"
    if alert_type == "SUPPORT_BROKEN":
        return f"{symbol} için destek bölgesi aşağı kırılmış olabilir. Risk koşullarını kontrol edin.{suffix}"
    if alert_type == "RESISTANCE_BROKEN":
        return f"{symbol} için direnç bölgesi aşılmış olabilir. Bu tek başına karar sebebi değildir.{suffix}"
    return f"{symbol} için alarm koşulu oluştu.{suffix}"
