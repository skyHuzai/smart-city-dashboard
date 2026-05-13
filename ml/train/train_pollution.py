"""
Pipeline d'entraînement XGBoost pour prédire la concentration NO2 du lendemain.

Ce module :
1. Se connecte à la base PostgreSQL (données réelles)
2. Effectue le feature engineering (météo, saisonnalité, historique NO2)
3. Entraîne un modèle XGBoost Regressor
4. Évalue les performances (RMSE, MAE, R²)
5. Exporte le modèle en .pkl

Utilisation :
    python train_pollution.py
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import joblib
import os
import json
import logging
from sqlalchemy import create_engine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/smart_city")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


class PollutionPredictorPipeline:
    """
    Pipeline XGBoost pour prédire la concentration NO2 du lendemain.

    Features :
    - temperature_moy, precipitations (météo du jour)
    - no2_j1, no2_j2, no2_j3 : historique NO2 des 3 derniers jours
    - mois, jour_semaine, saison
    - ville_id

    Target :
    - no2 du jour suivant (shift -1 par ville)
    """

    FEATURE_COLS = [
        'ville_id', 'temperature_moy', 'precipitations',
        'no2_j1', 'no2_j2', 'no2_j3',
        'mois', 'jour_semaine', 'saison'
    ]

    def __init__(self):
        os.makedirs(MODEL_DIR, exist_ok=True)
        self.model_save_path = os.path.join(MODEL_DIR, "xgboost_pollution.pkl")
        self.model = xgb.XGBRegressor(
            objective='reg:squarederror',
            n_estimators=150,
            learning_rate=0.05,
            max_depth=4,
            min_child_weight=3,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            verbosity=0
        )
        self.engine = create_engine(DATABASE_URL)
        self.metrics = {}

    def load_data(self) -> pd.DataFrame:
        """Charge les données air quality et météo depuis PostgreSQL."""
        logger.info("Chargement des données air quality + météo...")

        query = """
            SELECT 
                v.id as ville_id,
                v.nom as ville_nom,
                t.id as temps_id,
                t.mois,
                t.jour_semaine,
                f.temperature_moy,
                f.precipitations,
                f.no2,
                f.pm10,
                f.pm2_5,
                s.type as source_type
            FROM fact_mesures f
            JOIN dim_ville v ON f.ville_id = v.id
            JOIN dim_temps t ON f.temps_id = t.id
            JOIN dim_source s ON f.source_id = s.id
            WHERE s.type IN ('meteo', 'airquality')
        """
        df = pd.read_sql(query, self.engine)
        logger.info(f"  → {len(df)} lignes chargées ({df['source_type'].value_counts().to_dict()})")
        return df

    def prepare_daily_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """Fusionne météo et air quality par [ville_id, date]."""
        logger.info("Préparation du dataset journalier...")

        df_meteo = df[df['source_type'] == 'meteo'][
            ['ville_id', 'temps_id', 'mois', 'jour_semaine', 'temperature_moy', 'precipitations']
        ].copy()

        df_air = df[df['source_type'] == 'airquality'][
            ['ville_id', 'temps_id', 'no2', 'pm10', 'pm2_5']
        ].copy()

        merged = df_meteo.merge(df_air, on=['ville_id', 'temps_id'], how='inner')
        merged = merged.sort_values(by=['ville_id', 'temps_id'])

        logger.info(f"  → {len(merged)} lignes après jointure")
        return merged

    def feature_engineering(self, df: pd.DataFrame) -> pd.DataFrame:
        """Crée les features pour la prédiction de pollution."""
        logger.info("Feature engineering pollution...")

        df = df.copy()

        # Saisonnalité
        df['saison'] = df['mois'].apply(lambda m: (m % 12) // 3 + 1)

        # Historique NO2 : lag de 1, 2, 3 jours par ville
        df['no2_j1'] = df.groupby('ville_id')['no2'].shift(1)
        df['no2_j2'] = df.groupby('ville_id')['no2'].shift(2)
        df['no2_j3'] = df.groupby('ville_id')['no2'].shift(3)

        # Target : NO2 du lendemain
        df['target_no2'] = df.groupby('ville_id')['no2'].shift(-1)

        # Supprimer les lignes sans target ou sans historique
        df = df.dropna(subset=['target_no2', 'no2_j1'])

        logger.info(f"  → {len(df)} lignes après feature engineering")
        return df

    def train_and_evaluate(self, df: pd.DataFrame) -> dict:
        """Entraîne et évalue le modèle."""
        logger.info("=" * 50)
        logger.info("ENTRAÎNEMENT — Pollution (NO2)")
        logger.info("=" * 50)

        available_features = [f for f in self.FEATURE_COLS if f in df.columns]
        X = df[available_features].fillna(0)
        y = df['target_no2']

        logger.info(f"  → Features : {available_features}")
        logger.info(f"  → X shape  : {X.shape}")

        # Split temporel 80/20
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]

        logger.info(f"  → Train : {len(X_train)} | Test : {len(X_test)}")

        self.model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

        y_pred = self.model.predict(X_test)
        rmse = np.sqrt(mean_squared_error(y_test, y_pred))
        mae = mean_absolute_error(y_test, y_pred)
        r2 = r2_score(y_test, y_pred)

        self.metrics = {
            'rmse': round(rmse, 4),
            'mae': round(mae, 4),
            'r2': round(r2, 4),
            'train_size': len(X_train),
            'test_size': len(X_test),
            'features': available_features,
        }

        logger.info(f"  RMSE : {rmse:.4f}")
        logger.info(f"  MAE  : {mae:.4f}")
        logger.info(f"  R²   : {r2:.4f}")

        importances = dict(zip(available_features, self.model.feature_importances_))
        sorted_imp = sorted(importances.items(), key=lambda x: x[1], reverse=True)
        logger.info("  Feature Importance :")
        for feat, imp in sorted_imp:
            bar = "█" * int(imp * 50)
            logger.info(f"    {feat:25s} : {imp:.4f} {bar}")

        return self.metrics

    def save_model(self):
        """Sauvegarde le modèle et ses métriques."""
        joblib.dump(self.model, self.model_save_path)
        logger.info(f"  ✓ Modèle sauvegardé dans {self.model_save_path}")

        metrics_path = self.model_save_path.replace('.pkl', '_metrics.json')
        with open(metrics_path, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        logger.info(f"  ✓ Métriques sauvegardées dans {metrics_path}")

    def run_full_pipeline(self):
        """Pipeline complet."""
        logger.info("=" * 60)
        logger.info("PIPELINE ML — Prédiction Pollution (NO2)")
        logger.info("=" * 60)

        df_raw = self.load_data()
        df_daily = self.prepare_daily_dataset(df_raw)

        if len(df_daily) < 30:
            logger.error(f"Pas assez de données ({len(df_daily)} jours). Minimum 30 requis.")
            return

        df_features = self.feature_engineering(df_daily)

        if len(df_features) < 10:
            logger.error(f"Pas assez de données après feature engineering ({len(df_features)}).")
            return

        self.train_and_evaluate(df_features)
        self.save_model()

        logger.info("=" * 60)
        logger.info("PIPELINE POLLUTION TERMINÉ")
        logger.info("=" * 60)


if __name__ == "__main__":
    pipeline = PollutionPredictorPipeline()
    pipeline.run_full_pipeline()
