from fastapi import APIRouter
from typing import List, Optional
from pydantic import BaseModel
import os
import json
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/clustering",
    tags=["clustering"],
    responses={404: {"description": "Non trouvé"}},
)


# ─── Schemas ────────────────────────────────────────────────────────────────

class VilleCluster(BaseModel):
    ville_id: int
    ville_nom: str
    region: Optional[str]
    population: Optional[int]
    lat: Optional[float]
    lon: Optional[float]
    cluster: int
    cluster_name: str
    features: dict

class ClusterProfile(BaseModel):
    name: str
    n_villes: int
    villes: List[str]
    center: dict
    avg_values: dict

class ClusteringResponse(BaseModel):
    n_clusters: int
    silhouette_score: float
    features: List[str]
    villes: List[VilleCluster]
    cluster_profiles: dict


# ─── Data Loading ───────────────────────────────────────────────────────────

_clustering_cache = None

def _load_clustering_results() -> Optional[dict]:
    """Charge les résultats du clustering K-Means."""
    global _clustering_cache
    if _clustering_cache is not None:
        return _clustering_cache

    possible_paths = [
        "/app/ml/models/clustering_metrics.json",
        "./ml/models/clustering_metrics.json",
        "../ml/models/clustering_metrics.json",
    ]

    for path in possible_paths:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                _clustering_cache = json.load(f)
                logger.info(f"Clustering results chargés depuis {path}")
                return _clustering_cache

    return None


# ─── Endpoints ──────────────────────────────────────────────────────────────

@router.get("/", response_model=ClusteringResponse)
def get_clustering_results():
    """
    Retourne les résultats du clustering K-Means des villes.
    Chaque ville est assignée à un cluster avec un profil (Éco-Performante,
    Urbaine Dense, Transport Fragile, etc.).
    """
    results = _load_clustering_results()

    if results is None:
        return ClusteringResponse(
            n_clusters=0,
            silhouette_score=0.0,
            features=[],
            villes=[],
            cluster_profiles={}
        )

    return ClusteringResponse(**results)


@router.get("/ville/{ville_nom}")
def get_ville_cluster(ville_nom: str):
    """
    Retourne le cluster et le profil d'une ville spécifique.
    """
    results = _load_clustering_results()

    if results is None:
        return {"error": "Clustering non disponible"}

    for v in results.get("villes", []):
        if v["ville_nom"].lower() == ville_nom.lower():
            cluster_id = str(v["cluster"])
            profile = results.get("cluster_profiles", {}).get(cluster_id, {})
            return {
                "ville": v,
                "cluster_profile": profile,
                "similar_cities": [
                    c for c in profile.get("villes", [])
                    if c.lower() != ville_nom.lower()
                ]
            }

    return {"error": f"Ville '{ville_nom}' non trouvée"}
