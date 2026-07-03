from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from app.analysis.feature_engineering import FEATURE_NAMES, build_feature_rows, feature_vector


ModelName = Literal["logistic_regression", "random_forest", "gradient_boosting"]


@dataclass
class MLPrediction:
    score: float
    confidence: float
    predicted_class: int
    model_name: str
    model_version: str
    trained: bool


class MLStrategy:
    """Zaman bazlı ayrım kullanan, opsiyonel ve açıklanabilir klasik ML katmanı."""

    def __init__(self, model_name: ModelName = "logistic_regression", model_version: str = "ml-v1") -> None:
        self.model_name = model_name
        self.model_version = model_version
        self.model: Any | None = None
        self.metrics: dict[str, float] = {}

    def _build_model(self):
        if self.model_name == "logistic_regression":
            from sklearn.linear_model import LogisticRegression
            from sklearn.multiclass import OneVsRestClassifier
            from sklearn.pipeline import make_pipeline
            from sklearn.preprocessing import StandardScaler

            return make_pipeline(
                StandardScaler(),
                OneVsRestClassifier(
                    LogisticRegression(
                        max_iter=1500,
                        class_weight="balanced",
                        random_state=42,
                        solver="liblinear",
                    )
                ),
            )
        if self.model_name == "random_forest":
            from sklearn.ensemble import RandomForestClassifier

            return RandomForestClassifier(
                n_estimators=180,
                max_depth=6,
                min_samples_leaf=5,
                class_weight="balanced",
                random_state=42,
            )
        from sklearn.ensemble import GradientBoostingClassifier

        return GradientBoostingClassifier(
            n_estimators=120,
            max_depth=3,
            learning_rate=0.04,
            random_state=42,
        )

    def train_model(self, symbol: str, rows: list[dict[str, Any]]) -> dict[str, float]:
        features = build_feature_rows(symbol, rows)
        closes = [float(row["close"]) for row in rows]
        samples = []
        targets = []
        for index in range(200, len(rows) - 5):
            future_return = closes[index + 5] / closes[index] - 1
            target = 1 if future_return > 0.015 else -1 if future_return < -0.015 else 0
            samples.append(feature_vector(features[index]))
            targets.append(target)
        if len(samples) < 60 or len(set(targets)) < 2:
            raise ValueError("ML eğitimi için yeterli sınıf çeşitliliği/veri yok.")
        split = int(len(samples) * 0.8)
        x_train, x_test = samples[:split], samples[split:]
        y_train, y_test = targets[:split], targets[split:]
        self.model = self._build_model()
        self.model.fit(x_train, y_train)
        accuracy = float(self.model.score(x_test, y_test)) if x_test else 0.0
        self.metrics = {
            "accuracy": round(accuracy, 4),
            "train_samples": len(x_train),
            "test_samples": len(x_test),
            "split_index": split,
        }
        return self.metrics

    def predict_features(self, feature: dict[str, Any], allow_trained_model: bool = True) -> MLPrediction:
        if self.model is not None and allow_trained_model:
            probabilities = self.model.predict_proba([feature_vector(feature)])[0]
            classes = [int(value) for value in self.model.classes_]
            score = sum(class_value * probability for class_value, probability in zip(classes, probabilities)) * 100
            predicted = classes[max(range(len(probabilities)), key=lambda index: probabilities[index])]
            return MLPrediction(
                score=round(max(-100, min(100, score)), 2),
                confidence=round(float(max(probabilities)), 4),
                predicted_class=predicted,
                model_name=self.model_name,
                model_version=self.model_version,
                trained=True,
            )

        # Model dosyası yokken deterministik, geleceksiz başlangıç skoru.
        score = 0.0
        score += 14 if feature["price_above_sma20"] else -14
        score += 12 if feature["price_above_sma50"] else -12
        score += 12 if feature["sma20_above_sma50"] else -10
        score += max(-18, min(18, feature["momentum_20"] * 250))
        score += max(-12, min(12, feature["distance_to_sma20"] * 220))
        score += 8 if feature["macd_histogram"] > 0 else -8
        if feature["rsi_14"] > 72:
            score -= 8
        elif 40 <= feature["rsi_14"] <= 65:
            score += 6
        score = max(-100, min(100, score))
        predicted = 1 if score >= 20 else -1 if score <= -20 else 0
        return MLPrediction(
            score=round(score, 2),
            confidence=round(min(0.72, 0.42 + abs(score) / 220), 4),
            predicted_class=predicted,
            model_name="deterministic-baseline",
            model_version=self.model_version,
            trained=False,
        )

    def save_model(self, path: str | Path) -> None:
        if self.model is None:
            raise ValueError("Kaydedilecek eğitilmiş model yok.")
        import joblib

        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "model": self.model,
                "model_name": self.model_name,
                "model_version": self.model_version,
                "metrics": self.metrics,
                "features": FEATURE_NAMES,
            },
            destination,
        )

    def load_model(self, path: str | Path) -> None:
        import joblib

        payload = joblib.load(path)
        if payload.get("features") != FEATURE_NAMES:
            raise ValueError("Model feature şeması mevcut sürümle uyumlu değil.")
        self.model = payload["model"]
        self.model_name = payload["model_name"]
        self.model_version = payload["model_version"]
        self.metrics = payload.get("metrics", {})

    def evaluate_model(self) -> dict[str, float]:
        if self.model is None:
            raise ValueError("Model henüz eğitilmedi veya yüklenmedi.")
        return dict(self.metrics)
