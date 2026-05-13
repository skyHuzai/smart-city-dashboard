"""
Pipeline d'entraînement XGBoost pour prédire le taux de retard SNCF.

Ce module :
1. Se connecte à la base PostgreSQL (données réelles)
2. Effectue le feature engineering (séries temporelles, météo, saisonnalité)
3. Entraîne un modèle XGBoost Regressor
4. Évalue les performances (RMSE, MAE, R²)
5. Exporte le modèle en .pkl pour utilisation par l'API FastAPI

Utilisation :
    python train_retards.py
"""

import pandas as pd
import numpy as np
import xgboost as xgb
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.preprocessing import LabelEncoder
import joblib
import os
import logging
from sqlalchemy import create_engine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/smart_city")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


class RetardPredictorPipeline:
    """
    Pipeline d'entraînement XGBoost pour prédire le taux de retard (mois suivant).

    Features utilisées :
    - ville_id : identifiant de la ville
    - precipitations : précipitations mensuelles moyennes (source: Open-Meteo)
    - temperature_moy : température mensuelle moyenne (source: Open-Meteo)
    - no2 : concentration NO2 mensuelle moyenne (source: Open-Meteo Air Quality)
    - mois : mois de l'année (1-12, saisonnalité)
    - saison : saison (1=hiver, 2=printemps, 3=été, 4=automne)
    - retard_moyen_3m : moyenne glissante du taux de retard sur 3 mois (historique)

    Target :
    - taux_retard du mois suivant (shift -1 par ville)
    """

    FEATURE_COLS = [
        'ville_id', 'precipitations', 'temperature_moy', 'no2',
        'mois', 'jour_semaine', 'saison', 'retard_moyen_3m'
    ]

    def __init__(self, model_save_path: str = None):
        if model_save_path is None:
            os.makedirs(MODEL_DIR, exist_ok=True)
            model_save_path = os.path.join(MODEL_DIR, "xgboost_retards.pkl")
        self.model_save_path = model_save_path
        self.model = xgb.XGBRegressor(
            objective='reg:squarederror',
            n_estimators=200,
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
        """
        Charge les données depuis la base PostgreSQL.
        Jointure entre fact_mesures, dim_temps, dim_ville et dim_source.
        """
        logger.info("Chargement des données depuis PostgreSQL...")

        query = """
            SELECT 
                v.id as ville_id,
                v.nom as ville_nom,
                t.id as temps_id,
                t.annee,
                t.mois,
                t.jour_semaine,
                t.is_weekend,
                f.temperature_moy,
                f.precipitations,
                f.no2,
                f.pm10,
                f.pm2_5,
                f.total_trains,
                f.trains_retardes,
                f.trains_annules,
                f.taux_retard,
                s.type as source_type
            FROM fact_mesures f
            JOIN dim_ville v ON f.ville_id = v.id
            JOIN dim_temps t ON f.temps_id = t.id
            JOIN dim_source s ON f.source_id = s.id
        """

        df = pd.read_sql(query, self.engine)
        logger.info(f"  → {len(df)} lignes chargées")
        logger.info(f"  → Sources : {df['source_type'].value_counts().to_dict()}")
        logger.info(f"  → Villes  : {df['ville_nom'].nunique()}")
        return df

    def prepare_monthly_dataset(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prépare un dataset mensuel consolidé en fusionnant les 3 sources
        (météo, air quality, SNCF) sur [ville_id, mois].
        """
        logger.info("Préparation du dataset mensuel consolidé...")

        # Séparer par source
        df_meteo = df[df['source_type'] == 'meteo'].copy()
        df_air = df[df['source_type'] == 'airquality'].copy()
        df_sncf = df[df['source_type'] == 'sncf'].copy()

        # Créer une clé mois unifiée (YYYY-MM)
        df_meteo['mois_key'] = df_meteo['temps_id'].str[:7]
        df_air['mois_key'] = df_air['temps_id'].str[:7]
        df_sncf['mois_key'] = df_sncf['temps_id']  # Déjà au format YYYY-MM

        # Agréger météo au niveau mensuel par ville
        meteo_monthly = df_meteo.groupby(['ville_id', 'mois_key']).agg({
            'temperature_moy': 'mean',
            'precipitations': 'mean'
        }).reset_index()

        # Agréger air quality au niveau mensuel par ville
        air_monthly = df_air.groupby(['ville_id', 'mois_key']).agg({
            'no2': 'mean',
            'pm10': 'mean',
            'pm2_5': 'mean'
        }).reset_index()

        # SNCF déjà mensuel
        sncf_monthly = df_sncf[['ville_id', 'mois_key', 'mois', 'jour_semaine',
                                 'total_trains', 'trains_retardes', 'trains_annules', 'taux_retard']].copy()

        # Merge des 3 sources sur [ville_id, mois_key]
        merged = sncf_monthly.merge(meteo_monthly, on=['ville_id', 'mois_key'], how='left')
        merged = merged.merge(air_monthly, on=['ville_id', 'mois_key'], how='left')

        logger.info(f"  → Dataset mensuel fusionné : {len(merged)} lignes")
        logger.info(f"  → Colonnes : {list(merged.columns)}")
        logger.info(f"  → NaN par colonne :")
        for col in merged.columns:
            na = merged[col].isna().sum()
            if na > 0:
                logger.info(f"      {col}: {na} NaN")

        return merged

    def feature_engineering(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Crée des features avancées pour XGBoost.

        Features créées :
        - saison : 1=hiver, 2=printemps, 3=été, 4=automne
        - retard_moyen_3m : rolling average du taux de retard sur 3 mois (par ville)
        - target_retard : taux de retard du mois suivant (shift -1 par ville)
        """
        logger.info("Feature engineering...")

        df = df.copy()

        # Saisonnalité
        df['saison'] = df['mois'].apply(lambda m: (m % 12) // 3 + 1)

        # Tri chronologique par ville
        df = df.sort_values(by=['ville_id', 'mois_key'])

        # Rolling average du taux de retard (fenêtre de 3 mois par ville)
        df['retard_moyen_3m'] = df.groupby('ville_id')['taux_retard'].transform(
            lambda x: x.rolling(3, min_periods=1).mean()
        )

        # Target : taux de retard du mois suivant
        df['target_retard'] = df.groupby('ville_id')['taux_retard'].shift(-1)

        # Supprimer les derniers mois sans target (NaN du shift)
        before = len(df)
        df = df.dropna(subset=['target_retard'])
        logger.info(f"  → {before - len(df)} lignes supprimées (pas de target futur)")

        # Remplir les NaN des features météo/air par interpolation
        for col in ['temperature_moy', 'precipitations', 'no2', 'pm10', 'pm2_5']:
            if col in df.columns:
                na_before = df[col].isna().sum()
                df[col] = df.groupby('ville_id')[col].transform(
                    lambda x: x.interpolate(method='linear', limit_direction='both')
                )
                # Fallback pour les NaN restants : moyenne globale
                if df[col].isna().any():
                    df[col] = df[col].fillna(df[col].mean())
                na_after = df[col].isna().sum()
                if na_before > 0:
                    logger.info(f"  → {col}: {na_before} NaN → {na_after} NaN (interpolation + fillna)")

        logger.info(f"  → Dataset final : {len(df)} lignes, {len(df.columns)} colonnes")
        return df

    def train_and_evaluate(self, df: pd.DataFrame) -> dict:
        """
        Entraîne le modèle XGBoost et évalue les performances.
        Split temporel (80/20) sans shuffle pour respecter la série temporelle.
        """
        logger.info("=" * 50)
        logger.info("ENTRAÎNEMENT DU MODÈLE")
        logger.info("=" * 50)

        # Vérifier que toutes les features existent
        available_features = [f for f in self.FEATURE_COLS if f in df.columns]
        missing = [f for f in self.FEATURE_COLS if f not in df.columns]
        if missing:
            logger.warning(f"  ⚠ Features manquantes : {missing}")

        X = df[available_features].copy()
        y = df['target_retard'].copy()

        # Remplir les NaN restants
        X = X.fillna(0)

        logger.info(f"  → Features : {available_features}")
        logger.info(f"  → X shape  : {X.shape}")
        logger.info(f"  → y shape  : {y.shape}")
        logger.info(f"  → y stats  : mean={y.mean():.2f}, std={y.std():.2f}, min={y.min():.2f}, max={y.max():.2f}")

        # Split temporel 80/20 (pas de shuffle pour time series)
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]

        logger.info(f"  → Train : {len(X_train)} lignes | Test : {len(X_test)} lignes")

        # Entraînement
        logger.info("  → Entraînement XGBoost en cours...")
        self.model.fit(
            X_train, y_train,
            eval_set=[(X_test, y_test)],
            verbose=False
        )

        # Évaluation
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
            'n_estimators': self.model.n_estimators,
            'max_depth': self.model.max_depth,
            'learning_rate': self.model.learning_rate,
        }

        logger.info("=" * 50)
        logger.info("RÉSULTATS DE L'ÉVALUATION")
        logger.info("=" * 50)
        logger.info(f"  RMSE  : {rmse:.4f}")
        logger.info(f"  MAE   : {mae:.4f}")
        logger.info(f"  R²    : {r2:.4f}")
        logger.info("")

        # Feature importance
        importances = dict(zip(available_features, self.model.feature_importances_))
        sorted_imp = sorted(importances.items(), key=lambda x: x[1], reverse=True)
        logger.info("  Feature Importance :")
        for feat, imp in sorted_imp:
            bar = "█" * int(imp * 50)
            logger.info(f"    {feat:25s} : {imp:.4f} {bar}")

        # Exemples de prédictions
        logger.info("")
        logger.info("  Exemples de prédictions (test set) :")
        for i in range(min(10, len(y_test))):
            real = y_test.iloc[i]
            pred = y_pred[i]
            diff = abs(real - pred)
            logger.info(f"    Réel: {real:6.2f}% | Prédit: {pred:6.2f}% | Erreur: {diff:5.2f}%")

        return self.metrics

    def save_model(self):
        """Sérialise le modèle et les métadonnées avec Joblib."""
        os.makedirs(os.path.dirname(self.model_save_path), exist_ok=True)

        # Sauvegarder le modèle
        joblib.dump(self.model, self.model_save_path)
        logger.info(f"  ✓ Modèle sauvegardé dans {self.model_save_path}")

        # Sauvegarder les métriques
        metrics_path = self.model_save_path.replace('.pkl', '_metrics.json')
        import json
        with open(metrics_path, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        logger.info(f"  ✓ Métriques sauvegardées dans {metrics_path}")

    def run_full_pipeline(self):
        """Exécute le pipeline complet : chargement → features → entraînement → sauvegarde."""
        logger.info("=" * 60)
        logger.info("PIPELINE ML COMPLET — Prédiction Retards SNCF")
        logger.info("=" * 60)

        # 1. Chargement
        df_raw = self.load_data()

        # 2. Préparation mensuelle
        df_monthly = self.prepare_monthly_dataset(df_raw)

        if len(df_monthly) < 10:
            logger.error(f"Pas assez de données mensuelles ({len(df_monthly)} lignes). "
                         "Le modèle nécessite au minimum 10 mois de données SNCF.")
            return

        # 3. Feature engineering
        df_features = self.feature_engineering(df_monthly)

        if len(df_features) < 5:
            logger.error(f"Pas assez de données après feature engineering ({len(df_features)} lignes).")
            return

        # 4. Entraînement
        metrics = self.train_and_evaluate(df_features)

        # 5. Sauvegarde
        self.save_model()

        logger.info("")
        logger.info("=" * 60)
        logger.info("PIPELINE TERMINÉ AVEC SUCCÈS")
        logger.info("=" * 60)
        return metrics


if __name__ == "__main__":
    pipeline = RetardPredictorPipeline()
    pipeline.run_full_pipeline()
