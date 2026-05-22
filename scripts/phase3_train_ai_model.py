"""
PHASE 3: AI MODEL TRAINING
earthquake_complete_system/phase3_train_ai_model.py

Train a Random Forest model for earthquake risk classification
Dataset columns: magnitude, depth
Target: risk_level (low, medium, high)

Run after Phase 2:
    python phase3_train_ai_model.py
"""

import pandas as pd
import numpy as np
import pickle
import logging
from datetime import datetime, timedelta
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score,
    precision_score, recall_score, f1_score
)
from sklearn.ensemble import RandomForestClassifier
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration
DATASET_FILE = "data/earthquake_dataset.csv"
MODEL_DIR = "models/"
RF_MODEL = f"{MODEL_DIR}random_forest_model.pkl"
SCALER_FILE = f"{MODEL_DIR}scaler.pkl"
ENCODER_FILE = f"{MODEL_DIR}label_encoder.pkl"


class EarthquakeAIModel:
    """Train and evaluate the Random Forest risk classification model."""

    def __init__(self):
        self.df = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.rf_model = None
        self.results = {}

    def load_data(self, filepath: str) -> pd.DataFrame:
        """Load earthquake dataset"""
        logger.info(f"📂 Loading dataset from {filepath}...")
        self.df = pd.read_csv(filepath)
        
        # Sample for faster processing
        if len(self.df) > 5000:
            self.df = self.df.sample(5000, random_state=42)
            logger.info(f"📊 Sampled to {len(self.df)} records for faster training")
        
        logger.info(f"✅ Loaded {len(self.df)} records")
        logger.info(f"   Columns: {list(self.df.columns)}")
        
        return self.df

    def feature_engineering(self):
        """
        Create features for the model
        
        Features:
        - magnitude: Earthquake magnitude
        - depth: Earthquake depth in km
        - latitude: Geographic latitude
        - longitude: Geographic longitude
        - seismic_gap: Time since last earthquake in area
        - frequency: Number of earthquakes in time window
        - energy: Energy released
        """
        logger.info("🔧 Feature Engineering...")

        # 1. Basic features (already in data)
        basic_features = ['magnitude', 'depth', 'latitude', 'longitude']
        
        # 2. Temporal features (Seismic Gap)
        logger.info("   📅 Creating seismic_gap feature...")
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        self.df['seismic_gap'] = self.df.groupby('location')['timestamp'].diff().dt.total_seconds() / 86400
        self.df['seismic_gap'].fillna(0, inplace=True)
        
        # 3. Frequency features (Earthquakes per location in 30 days)
        logger.info("   📊 Creating frequency feature...")
        self.df['timestamp'] = pd.to_datetime(self.df['timestamp'])
        self.df = self.df.sort_values('timestamp')
        
        def count_earthquakes_window(group):
            frequencies = []
            for idx, row in group.iterrows():
                window_start = row['timestamp'] - timedelta(days=30)
                count = len(group[(group['timestamp'] >= window_start) & 
                                 (group['timestamp'] <= row['timestamp'])])
                frequencies.append(count)
            return frequencies
        
        self.df['frequency'] = self.df.groupby('location').apply(
            lambda x: pd.Series(count_earthquakes_window(x), index=x.index)
        ).values
        
        # 4. Energy features
        logger.info("   ⚡ Creating energy feature...")
        # Energy released by earthquake: E = 10^(1.5*M + 4.8)
        self.df['energy'] = 10 ** (1.5 * self.df['magnitude'] + 4.8)
        
        # Handle missing values
        for col in ['seismic_gap', 'frequency', 'energy']:
            self.df[col].fillna(self.df[col].mean(), inplace=True)

        logger.info("✅ Feature engineering complete")
        logger.info(f"   Features created: {basic_features + ['seismic_gap', 'frequency', 'energy']}")

        return self.df

    def create_target_variable(self):
        """
        Create target variable: risk_level
        
        Rules:
        - HIGH: magnitude >= 6.0 OR shallow magnitude >= 5.5
        - MEDIUM: magnitude >= 4.5
        - LOW: Everything else
        """
        logger.info("🎯 Creating target variable (risk_level)...")

        def classify_risk(row):
            magnitude = row['magnitude']
            depth = row['depth']
            
            # HIGH risk
            if magnitude >= 6.0 or (magnitude >= 5.5 and depth <= 70):
                return 'high'
            # MEDIUM risk
            elif magnitude >= 4.5:
                return 'medium'
            # LOW risk
            else:
                return 'low'

        self.df['risk_level'] = self.df.apply(classify_risk, axis=1)

        # Show distribution
        logger.info("   Risk distribution:")
        for risk in ['low', 'medium', 'high']:
            count = (self.df['risk_level'] == risk).sum()
            pct = (count / len(self.df)) * 100
            logger.info(f"      {risk.upper()}: {count} ({pct:.1f}%)")

        return self.df

    def prepare_data(self):
        """Prepare data for model training"""
        logger.info("📊 Preparing data for training...")

        # Select features
        feature_columns = ['magnitude', 'depth']
        
        X = self.df[feature_columns]
        y = self.df['risk_level']

        balanced_df = pd.concat([X, y], axis=1)
        max_class_size = balanced_df['risk_level'].value_counts().max()
        balanced_df = pd.concat(
            [
                group.sample(max_class_size, replace=True, random_state=42)
                for _, group in balanced_df.groupby('risk_level')
            ],
            ignore_index=True,
        )

        X = balanced_df[feature_columns]
        y = balanced_df['risk_level']

        # Encode target variable
        y_encoded = self.label_encoder.fit_transform(y)
        logger.info(f"   Risk classes: {dict(zip(self.label_encoder.classes_, self.label_encoder.transform(self.label_encoder.classes_)))}")

        # Split data: 80% train, 20% test
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y_encoded, test_size=0.2, random_state=42
        )

        # Scale features
        self.X_train = self.scaler.fit_transform(self.X_train)
        self.X_test = self.scaler.transform(self.X_test)

        logger.info(f"✅ Data prepared:")
        logger.info(f"   Training set: {len(self.X_train)} samples")
        logger.info(f"   Test set: {len(self.X_test)} samples")
        logger.info(f"   Features: {feature_columns}")

        return self.X_train, self.X_test, self.y_train, self.y_test

    def train_random_forest(self):
        """Train Random Forest model"""
        logger.info("\n🌲 Training Random Forest Model...")

        self.rf_model = RandomForestClassifier(
            n_estimators=200,
            max_depth=5,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'
        )

        self.rf_model.fit(self.X_train, self.y_train)

        logger.info("✅ Random Forest training complete")

        # Evaluate
        self._evaluate_model(self.rf_model, "Random Forest")

    def _evaluate_model(self, model, model_name: str):
        """Evaluate model performance"""
        logger.info(f"\n📊 Evaluating {model_name}...")

        # Predictions
        y_pred = model.predict(self.X_test)
        
        # Metrics
        accuracy = accuracy_score(self.y_test, y_pred)
        precision = precision_score(self.y_test, y_pred, average='weighted', zero_division=0)
        recall = recall_score(self.y_test, y_pred, average='weighted', zero_division=0)
        f1 = f1_score(self.y_test, y_pred, average='weighted', zero_division=0)

        logger.info(f"\n   📈 {model_name} Performance:")
        logger.info(f"      Accuracy:  {accuracy:.4f} ({accuracy*100:.2f}%)")
        logger.info(f"      Precision: {precision:.4f}")
        logger.info(f"      Recall:    {recall:.4f}")
        logger.info(f"      F1-Score:  {f1:.4f}")

        # Confusion Matrix
        cm = confusion_matrix(self.y_test, y_pred)
        logger.info(f"\n   🔍 Confusion Matrix:")
        class_names = self.label_encoder.classes_
        for i, row in enumerate(cm):
            logger.info(f"      {class_names[i]}: {row}")

        # Classification Report
        logger.info(f"\n   📋 Classification Report:")
        cr = classification_report(self.y_test, y_pred, 
                                   target_names=self.label_encoder.classes_,
                                   zero_division=0)
        logger.info(f"\n{cr}")

        # Store results
        self.results[model_name] = {
            "accuracy": float(accuracy),
            "precision": float(precision),
            "recall": float(recall),
            "f1_score": float(f1),
            "confusion_matrix": cm.tolist()
        }

    def save_models(self):
        """Save trained models to disk"""
        logger.info("\n💾 Saving models...")

        # Create models directory if it doesn't exist
        import os
        os.makedirs(MODEL_DIR, exist_ok=True)

        if self.rf_model:
            with open(RF_MODEL, 'wb') as f:
                pickle.dump(self.rf_model, f)
            logger.info(f"   ✅ Random Forest saved: {RF_MODEL}")

        # Save scaler
        with open(SCALER_FILE, 'wb') as f:
            pickle.dump(self.scaler, f)
        logger.info(f"   ✅ Scaler saved: {SCALER_FILE}")

        # Save encoder
        with open(ENCODER_FILE, 'wb') as f:
            pickle.dump(self.label_encoder, f)
        logger.info(f"   ✅ Encoder saved: {ENCODER_FILE}")

        # Save results as JSON
        with open(f"{MODEL_DIR}results.json", 'w') as f:
            json.dump(self.results, f, indent=2)
        logger.info(f"   ✅ Results saved: {MODEL_DIR}results.json")

    def run_pipeline(self):
        """Run complete training pipeline"""
        logger.info("""
╔════════════════════════════════════════════════════════════╗
║            PHASE 3: AI MODEL TRAINING                      ║
║                                                            ║
║   Training Random Forest for earthquake severity risk    ║
║   risk classification                                     ║
║                                                            ║
║   Target: Predict risk_level (low, medium, high)         ║
╚════════════════════════════════════════════════════════════╝
""")

        self.load_data(DATASET_FILE)
        self.create_target_variable()
        self.prepare_data()
        self.train_random_forest()
        self.save_models()

        logger.info("\n" + "="*60)
        logger.info("✅ PHASE 3 COMPLETE!")
        logger.info("="*60)
        logger.info(f"\nModels saved in: {MODEL_DIR}")
        logger.info(f"  - {RF_MODEL}")
        logger.info(f"  - {SCALER_FILE}")
        logger.info(f"  - {ENCODER_FILE}")
        logger.info(f"\nNext: Phase 4 - SMS Alert System")


if __name__ == "__main__":
    try:
        model = EarthquakeAIModel()
        model.run_pipeline()
    except FileNotFoundError:
        logger.error(f"❌ Dataset not found: {DATASET_FILE}")
        logger.error("Run Phase 2 first: python phase2_download_dataset.py")
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
