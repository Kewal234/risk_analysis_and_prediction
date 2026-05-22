"""Random Forest risk classification for seismic parameters."""

from __future__ import annotations

from pathlib import Path
import logging
import math
import pickle
import warnings
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "models"

MODEL_FEATURE_COLUMNS = [
    "magnitude",
    "depth",
]


class EarthquakeAIRiskService:
    """Load the Random Forest model and classify earthquake severity risk."""

    def __init__(self) -> None:
        self._loaded = False
        self.scaler = None
        self.label_encoder = None
        self.random_forest_model = None

    def load(self) -> None:
        if self._loaded:
            return

        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with open(MODEL_DIR / "scaler.pkl", "rb") as f:
                    self.scaler = pickle.load(f)
                with open(MODEL_DIR / "label_encoder.pkl", "rb") as f:
                    self.label_encoder = pickle.load(f)
                with open(MODEL_DIR / "random_forest_model.pkl", "rb") as f:
                    self.random_forest_model = pickle.load(f)
        except FileNotFoundError as exc:
            raise RuntimeError("Random Forest model files are missing.") from exc

        self._loaded = True
        logger.info("Random Forest risk model loaded")

    def predict(self, seismic_data: dict[str, Any]) -> dict[str, Any]:
        """Return risk level and confidence for one earthquake input."""
        self.load()

        feature_frame = self._build_feature_frame([seismic_data])
        scaled_features = self.scaler.transform(feature_frame)
        prediction = self.random_forest_model.predict(scaled_features)[0]
        probabilities = self.random_forest_model.predict_proba(scaled_features)[0]

        risk_level = self.label_encoder.inverse_transform([prediction])[0].upper()
        confidence = int(round(float(np.max(probabilities)) * 100))

        return {
            "risk_level": risk_level,
            "confidence": confidence,
        }

    def predict_many(self, earthquakes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Classify multiple earthquake rows in one model call."""
        self.load()

        if not earthquakes:
            return []

        feature_frame = self._build_feature_frame(earthquakes)
        scaled_features = self.scaler.transform(feature_frame)
        predictions = self.random_forest_model.predict(scaled_features)
        probabilities = self.random_forest_model.predict_proba(scaled_features)
        risk_levels = self.label_encoder.inverse_transform(predictions)

        return [
            {
                "risk_level": str(risk_levels[index]).upper(),
                "confidence": int(round(float(np.max(probabilities[index])) * 100)),
            }
            for index in range(len(earthquakes))
        ]

    def _build_feature_frame(self, rows: list[dict[str, Any]]) -> pd.DataFrame:
        model_rows = []

        for row in rows:
            feature_row = {
                "magnitude": float(row["magnitude"]),
                "depth": float(row["depth"]),
            }

            for key, value in feature_row.items():
                if not math.isfinite(value):
                    feature_row[key] = 0.0

            model_rows.append(feature_row)

        return pd.DataFrame(model_rows, columns=MODEL_FEATURE_COLUMNS)

ai_risk_service = EarthquakeAIRiskService()
