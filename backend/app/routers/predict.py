from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from datetime import datetime
import numpy as np
import os
import json
import logging

from ..dependencies import get_db
from ..models.domain import FactMesures, DimVille, DimTemps

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/predict",
    tags=["predict"],
    responses={404: {"description": "Non trouvé"}},
)

# ─── Schemas ────────────────────────────────────────────────────────────────

class PredictionResponse(BaseModel):
    ville: str
    taux_retard_predit: float
    confiance: str
    features_utilisees: dict
    message: str

class PredictionAllResponse(BaseModel):
    predictions: List[PredictionResponse]
    model_info: dict

class PollutionPredictionResponse(BaseModel):
    ville: str
    no2_predit: float
    confiance: str
    features_utilisees: dict
    message: str

class PollutionAllResponse(BaseModel):
    predictions: List[PollutionPredictionResponse]
    model_info: dict

class ModelMetricsResponse(BaseModel):
    retards: Optional[dict] = None
    pollution: Optional[dict] = None
    clustering: Optional[dict] = None

# ─── Model Loading (avec cache) ────────────────────────────────────────────

_model_cache: Dict[str, Any] = {}

def _find_model_file(filename: str) -> Optional[str]:
    """Cherche un fichier modèle dans les chemins possibles."""
    possible_paths = [
        f"/app/ml/models/{filename}",
        f"./ml/models/{filename}",
        f"../ml/models/{filename}",
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None

def _load_model(filename: str):
    """Charge un modèle XGBoost pré-entraîné avec cache en mémoire."""
    if filename in _model_cache:
        return _model_cache[filename]

    path = _find_model_file(filename)
    if path:
        import joblib
        model = joblib.load(path)
        _model_cache[filename] = model
        logger.info(f"Modèle chargé depuis {path}")
        return model
    return None

def _load_metrics(filename: str) -> Optional[dict]:
    """Charge les métriques d'un modèle."""
    path = _find_model_file(filename)
    if path:
        with open(path, 'r') as f:
            return json.load(f)
    return None


# ─── Endpoint 1 : Prédiction Retards SNCF ──────────────────────────────────

@router.get("/retards", response_model=PredictionAllResponse)
def predict_retards(
    ville: Optional[str] = Query(None, description="Nom de la ville (toutes si vide)"),
    db: Session = Depends(get_db)
):
    """
    Prédit le taux de retard du mois prochain en utilisant le modèle XGBoost.
    Si le modèle n'est pas disponible, utilise une estimation statistique simple.
    """
    model = _load_model("xgboost_retards.pkl")
    use_ml = model is not None

    # Récupérer les dernières données par ville
    villes_query = db.query(DimVille)
    if ville:
        villes_query = villes_query.filter(DimVille.nom.ilike(f"%{ville}%"))
    villes = villes_query.all()

    predictions = []

    for v in villes:
        # Récupérer les moyennes récentes pour cette ville
        recent_retard = (
            db.query(func.avg(FactMesures.taux_retard))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.taux_retard.is_not(None))
            .scalar()
        )

        recent_precip = (
            db.query(func.avg(FactMesures.precipitations))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.precipitations.is_not(None))
            .scalar()
        )

        recent_temp = (
            db.query(func.avg(FactMesures.temperature_moy))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.temperature_moy.is_not(None))
            .scalar()
        )

        recent_no2 = (
            db.query(func.avg(FactMesures.no2))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.no2.is_not(None))
            .scalar()
        )

        avg_retard = float(recent_retard) if recent_retard else 10.0
        avg_precip = float(recent_precip) if recent_precip else 3.0
        avg_temp = float(recent_temp) if recent_temp else 15.0
        avg_no2 = float(recent_no2) if recent_no2 else 10.0

        # Préparer les features (doivent matcher exactement le modèle entraîné)
        now = datetime.now()
        mois_prochain = now.month % 12 + 1
        saison = (mois_prochain % 12) // 3 + 1  # 1=hiver, 2=printemps, 3=été, 4=automne

        # Features identiques au modèle entraîné :
        # ['ville_id', 'precipitations', 'temperature_moy', 'no2', 'mois', 'jour_semaine', 'saison', 'retard_moyen_3m']
        features = {
            'ville_id': v.id,
            'precipitations': round(avg_precip, 2),
            'temperature_moy': round(avg_temp, 2),
            'no2': round(avg_no2, 2),
            'mois': mois_prochain,
            'jour_semaine': 0,  # Premier jour du mois
            'saison': saison,
            'retard_moyen_3m': round(avg_retard, 2)
        }

        if use_ml:
            try:
                import pandas as pd
                X = pd.DataFrame([features])
                feature_cols = ['ville_id', 'precipitations', 'temperature_moy', 'no2', 'mois', 'jour_semaine', 'saison', 'retard_moyen_3m']
                prediction = float(model.predict(X[feature_cols])[0])
                prediction = max(0, min(100, prediction))  # Clamp entre 0 et 100
                confiance = "Haute (modèle XGBoost)"
                message = f"Prédiction XGBoost pour {v.nom} : {prediction:.2f}% de retard estimé"
            except Exception as e:
                prediction = avg_retard * (1 + 0.05 * (avg_precip / 5))
                confiance = "Basse (fallback statistique)"
                message = f"Erreur ML ({e}), estimation statistique utilisée"
        else:
            # Estimation statistique simple
            impact_meteo = 1 + 0.02 * max(0, avg_precip - 3)
            prediction = avg_retard * impact_meteo
            prediction = max(0, min(100, prediction))
            confiance = "Moyenne (estimation statistique)"
            message = f"Modèle ML non chargé, estimation basée sur historique + météo"

        predictions.append(PredictionResponse(
            ville=v.nom,
            taux_retard_predit=round(prediction, 2),
            confiance=confiance,
            features_utilisees=features,
            message=message
        ))

    predictions.sort(key=lambda x: x.taux_retard_predit, reverse=True)

    return PredictionAllResponse(
        predictions=predictions,
        model_info={
            "type": "XGBoost Regressor" if use_ml else "Estimation Statistique",
            "loaded": use_ml,
            "features": ['ville_id', 'precipitations', 'temperature_moy', 'no2', 'mois', 'jour_semaine', 'saison', 'retard_moyen_3m']
        }
    )


# ─── Endpoint 2 : Prédiction Pollution (NO2) ───────────────────────────────

@router.get("/pollution", response_model=PollutionAllResponse)
def predict_pollution(
    ville: Optional[str] = Query(None, description="Nom de la ville (toutes si vide)"),
    db: Session = Depends(get_db)
):
    """
    Prédit la concentration NO2 du lendemain en utilisant le modèle XGBoost pollution.
    Utilise les 3 derniers jours de NO2 comme features (lag temporel).
    """
    model = _load_model("xgboost_pollution.pkl")
    use_ml = model is not None

    villes_query = db.query(DimVille)
    if ville:
        villes_query = villes_query.filter(DimVille.nom.ilike(f"%{ville}%"))
    villes = villes_query.all()

    predictions = []

    for v in villes:
        # Récupérer les 3 dernières valeurs NO2 pour cette ville (lag features)
        from sqlalchemy import desc
        recent_no2_rows = (
            db.query(FactMesures.no2)
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.no2.is_not(None))
            .order_by(desc(FactMesures.temps_id))
            .limit(3)
            .all()
        )

        no2_values = [float(r.no2) for r in recent_no2_rows if r.no2 is not None]
        no2_j1 = no2_values[0] if len(no2_values) >= 1 else 10.0
        no2_j2 = no2_values[1] if len(no2_values) >= 2 else no2_j1
        no2_j3 = no2_values[2] if len(no2_values) >= 3 else no2_j2

        # Météo récente
        recent_temp = (
            db.query(func.avg(FactMesures.temperature_moy))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.temperature_moy.is_not(None))
            .scalar()
        )
        recent_precip = (
            db.query(func.avg(FactMesures.precipitations))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.precipitations.is_not(None))
            .scalar()
        )

        avg_temp = float(recent_temp) if recent_temp else 15.0
        avg_precip = float(recent_precip) if recent_precip else 3.0

        now = datetime.now()
        mois = now.month
        jour_semaine = now.weekday()
        saison = (mois % 12) // 3 + 1

        # Features identiques au modèle pollution entraîné :
        # ['ville_id', 'temperature_moy', 'precipitations', 'no2_j1', 'no2_j2', 'no2_j3', 'mois', 'jour_semaine', 'saison']
        features = {
            'ville_id': v.id,
            'temperature_moy': round(avg_temp, 2),
            'precipitations': round(avg_precip, 2),
            'no2_j1': round(no2_j1, 2),
            'no2_j2': round(no2_j2, 2),
            'no2_j3': round(no2_j3, 2),
            'mois': mois,
            'jour_semaine': jour_semaine,
            'saison': saison,
        }

        if use_ml:
            try:
                import pandas as pd
                X = pd.DataFrame([features])
                feature_cols = ['ville_id', 'temperature_moy', 'precipitations', 'no2_j1', 'no2_j2', 'no2_j3', 'mois', 'jour_semaine', 'saison']
                prediction = float(model.predict(X[feature_cols])[0])
                prediction = max(0, prediction)  # NO2 ne peut pas être négatif
                confiance = "Haute (modèle XGBoost)"
                message = f"Prédiction NO2 pour {v.nom} : {prediction:.2f} µg/m³"
            except Exception as e:
                prediction = no2_j1 * 0.95  # Simple decay
                confiance = "Basse (fallback statistique)"
                message = f"Erreur ML ({e}), estimation par decay utilisée"
        else:
            # Estimation simple : moyenne pondérée des 3 derniers jours
            prediction = no2_j1 * 0.5 + no2_j2 * 0.3 + no2_j3 * 0.2
            confiance = "Moyenne (estimation statistique)"
            message = f"Modèle ML non chargé, estimation par moyenne pondérée"

        predictions.append(PollutionPredictionResponse(
            ville=v.nom,
            no2_predit=round(prediction, 2),
            confiance=confiance,
            features_utilisees=features,
            message=message
        ))

    predictions.sort(key=lambda x: x.no2_predit, reverse=True)

    return PollutionAllResponse(
        predictions=predictions,
        model_info={
            "type": "XGBoost Regressor (Pollution)" if use_ml else "Estimation Statistique",
            "loaded": use_ml,
            "target": "NO2 (µg/m³) — prédiction J+1",
            "features": ['ville_id', 'temperature_moy', 'precipitations', 'no2_j1', 'no2_j2', 'no2_j3', 'mois', 'jour_semaine', 'saison']
        }
    )


# ─── Endpoint 3 : Métriques et Feature Importance ──────────────────────────

@router.get("/metrics", response_model=ModelMetricsResponse)
def get_model_metrics():
    """
    Retourne les métriques d'évaluation (RMSE, MAE, R²) et les feature importances
    pour tous les modèles ML entraînés.
    """
    retards_metrics = _load_metrics("xgboost_retards_metrics.json")
    pollution_metrics = _load_metrics("xgboost_pollution_metrics.json")

    # Charger les feature importances depuis les modèles
    retards_model = _load_model("xgboost_retards.pkl")
    pollution_model = _load_model("xgboost_pollution.pkl")

    if retards_metrics and retards_model:
        try:
            features = retards_metrics.get("features", [])
            importances = retards_model.feature_importances_
            retards_metrics["feature_importance"] = {
                f: round(float(imp), 4)
                for f, imp in sorted(zip(features, importances), key=lambda x: x[1], reverse=True)
            }
        except Exception:
            pass

    if pollution_metrics and pollution_model:
        try:
            features = pollution_metrics.get("features", [])
            importances = pollution_model.feature_importances_
            pollution_metrics["feature_importance"] = {
                f: round(float(imp), 4)
                for f, imp in sorted(zip(features, importances), key=lambda x: x[1], reverse=True)
            }
        except Exception:
            pass

    # Clustering metrics si disponibles
    clustering_metrics = _load_metrics("clustering_metrics.json")

    return ModelMetricsResponse(
        retards=retards_metrics,
        pollution=pollution_metrics,
        clustering=clustering_metrics
    )

