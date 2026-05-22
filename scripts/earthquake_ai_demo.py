"""Simple Random Forest risk classification demo."""

import pickle

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "magnitude",
    "depth",
]

sample_data = {
    "magnitude": 5.2,
    "depth": 25.0,
    "latitude": 34.5,
    "longitude": -118.5,
}

with open("models/scaler.pkl", "rb") as f:
    scaler = pickle.load(f)

with open("models/label_encoder.pkl", "rb") as f:
    label_encoder = pickle.load(f)

with open("models/random_forest_model.pkl", "rb") as f:
    random_forest_model = pickle.load(f)

features = pd.DataFrame([sample_data], columns=FEATURE_COLUMNS)

scaled_features = scaler.transform(features)
prediction = random_forest_model.predict(scaled_features)[0]
probabilities = random_forest_model.predict_proba(scaled_features)[0]

risk_level = label_encoder.inverse_transform([prediction])[0].upper()
confidence = int(round(float(np.max(probabilities)) * 100))

print("RapidQuake Random Forest Demo")
print(f"Risk Level: {risk_level}")
print(f"Confidence: {confidence}%")
print("This system classifies severity risk from known seismic parameters.")
