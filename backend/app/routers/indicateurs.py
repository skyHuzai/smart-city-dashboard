from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_, text
from typing import List, Optional
from pydantic import BaseModel
import numpy as np

from ..dependencies import get_db
from ..models.domain import FactMesures, DimVille, DimTemps, DimSource

router = APIRouter(
    prefix="/indicateurs",
    tags=["indicateurs"],
    responses={404: {"description": "Non trouvé"}},
)

# ─── Schemas ────────────────────────────────────────────────────────────────

class CorrelationPoint(BaseModel):
    ville: str
    mois: str
    precipitations: Optional[float]
    taux_retard: Optional[float]

class CorrelationResponse(BaseModel):
    data: List[CorrelationPoint]
    pearson_r: Optional[float]
    pearson_p_interpretation: str

class SaisonnalitePoint(BaseModel):
    ville: str
    mois: int
    avg_no2: Optional[float]
    avg_pm10: Optional[float]
    avg_pm2_5: Optional[float]

class ResiliencePoint(BaseModel):
    ville: str
    avg_trains_annules: float
    avg_taux_retard: float
    nb_jours_intemperies: int
    score_resilience: float

class HeatmapPoint(BaseModel):
    jour_semaine: int
    jour_nom: str
    mois: int
    avg_taux_retard: Optional[float]

class ScoreQVTPoint(BaseModel):
    ville: str
    score_total: float
    score_transport: float
    score_air: float
    score_meteo: float
    avg_taux_retard: Optional[float]
    avg_no2: Optional[float]
    avg_temperature: Optional[float]

# ─── Indicateur 1 : Corrélation Pluie ↔ Retards ───────────────────────────

@router.get("/correlation-pluie-retards", response_model=CorrelationResponse)
def get_correlation_pluie_retards(
    ville: Optional[str] = Query(None, description="Nom de la ville (toutes si vide)"),
    db: Session = Depends(get_db)
):
    """
    Corrélation entre les précipitations mensuelles et le taux de retard SNCF.
    Retourne les points pour un scatter plot + le coefficient de Pearson.
    """
    # Sous-requête : météo mensuelle
    meteo_sub = (
        db.query(
            DimVille.nom.label("ville"),
            func.substr(DimTemps.id, 1, 7).label("mois"),
            func.avg(FactMesures.precipitations).label("precipitations")
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .join(DimSource, FactMesures.source_id == DimSource.id)
        .filter(DimSource.type == "meteo")
        .filter(FactMesures.precipitations.is_not(None))
    )
    if ville:
        meteo_sub = meteo_sub.filter(DimVille.nom.ilike(f"%{ville}%"))
    meteo_sub = meteo_sub.group_by(DimVille.nom, func.substr(DimTemps.id, 1, 7)).subquery()

    # Sous-requête : retards mensuels
    retards_sub = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.id.label("mois"),
            func.avg(FactMesures.taux_retard).label("taux_retard")
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .join(DimSource, FactMesures.source_id == DimSource.id)
        .filter(DimSource.type == "sncf")
        .filter(FactMesures.taux_retard.is_not(None))
    )
    if ville:
        retards_sub = retards_sub.filter(DimVille.nom.ilike(f"%{ville}%"))
    retards_sub = retards_sub.group_by(DimVille.nom, DimTemps.id).subquery()

    # Jointure des deux
    results = (
        db.query(
            meteo_sub.c.ville,
            meteo_sub.c.mois,
            meteo_sub.c.precipitations,
            retards_sub.c.taux_retard
        )
        .join(retards_sub, and_(
            meteo_sub.c.ville == retards_sub.c.ville,
            meteo_sub.c.mois == retards_sub.c.mois
        ))
        .all()
    )

    data = [
        CorrelationPoint(
            ville=r.ville, mois=r.mois,
            precipitations=round(r.precipitations, 2) if r.precipitations else None,
            taux_retard=round(r.taux_retard, 2) if r.taux_retard else None
        )
        for r in results
    ]

    # Calcul du coefficient de Pearson
    precips = [d.precipitations for d in data if d.precipitations is not None and d.taux_retard is not None]
    retards = [d.taux_retard for d in data if d.precipitations is not None and d.taux_retard is not None]

    pearson_r = None
    interpretation = "Données insuffisantes"
    if len(precips) >= 3:
        try:
            arr_p = np.array(precips)
            arr_r = np.array(retards)
            if arr_p.std() > 0 and arr_r.std() > 0:
                pearson_r = float(np.corrcoef(arr_p, arr_r)[0, 1])
                pearson_r = round(pearson_r, 4)
                if abs(pearson_r) < 0.3:
                    interpretation = "Corrélation faible"
                elif abs(pearson_r) < 0.7:
                    interpretation = "Corrélation modérée"
                else:
                    interpretation = "Corrélation forte"
                if pearson_r > 0:
                    interpretation += " positive (plus il pleut, plus de retards)"
                else:
                    interpretation += " négative"
        except Exception:
            pass

    return CorrelationResponse(data=data, pearson_r=pearson_r, pearson_p_interpretation=interpretation)


# ─── Indicateur 2 : Saisonnalité Pollution ─────────────────────────────────

@router.get("/saisonnalite-pollution", response_model=List[SaisonnalitePoint])
def get_saisonnalite_pollution(
    annee: Optional[int] = Query(None, description="Année (toutes si vide)"),
    db: Session = Depends(get_db)
):
    """
    Évolution mensuelle de la pollution (NO2, PM10, PM2.5) par ville.
    """
    query = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.mois.label("mois"),
            func.avg(FactMesures.no2).label("avg_no2"),
            func.avg(FactMesures.pm10).label("avg_pm10"),
            func.avg(FactMesures.pm2_5).label("avg_pm2_5")
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(FactMesures.no2.is_not(None))
    )

    if annee:
        query = query.filter(DimTemps.annee == annee)

    query = query.group_by(DimVille.nom, DimTemps.mois).order_by(DimTemps.mois)

    results = query.all()
    return [
        SaisonnalitePoint(
            ville=r.ville, mois=r.mois,
            avg_no2=round(r.avg_no2, 2) if r.avg_no2 else None,
            avg_pm10=round(r.avg_pm10, 2) if r.avg_pm10 else None,
            avg_pm2_5=round(r.avg_pm2_5, 2) if r.avg_pm2_5 else None
        )
        for r in results
    ]


# ─── Indicateur 3 : Villes Résilientes ─────────────────────────────────────

@router.get("/resilience", response_model=List[ResiliencePoint])
def get_resilience(db: Session = Depends(get_db)):
    """
    Classement des villes par résilience (capacité à maintenir le service
    malgré les intempéries). Score = 100 - taux_retard moyen en cas d'intempéries.
    """
    # On cherche les mois où il a beaucoup plu et le taux de retard associé
    # Jointure météo mensuelle + retards mensuels
    meteo_sub = (
        db.query(
            DimVille.nom.label("ville"),
            func.substr(DimTemps.id, 1, 7).label("mois"),
            func.sum(FactMesures.precipitations).label("total_precip")
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(FactMesures.precipitations.is_not(None))
        .group_by(DimVille.nom, func.substr(DimTemps.id, 1, 7))
        .having(func.sum(FactMesures.precipitations) > 50)  # Mois pluvieux > 50mm
        .subquery()
    )

    retards_sub = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.id.label("mois"),
            func.avg(FactMesures.taux_retard).label("avg_taux_retard"),
            func.avg(FactMesures.trains_annules).label("avg_annules")
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(FactMesures.total_trains.is_not(None))
        .group_by(DimVille.nom, DimTemps.id)
        .subquery()
    )

    results = (
        db.query(
            meteo_sub.c.ville,
            func.avg(retards_sub.c.avg_annules).label("avg_annules"),
            func.avg(retards_sub.c.avg_taux_retard).label("avg_taux_retard"),
            func.count().label("nb_mois")
        )
        .join(retards_sub, and_(
            meteo_sub.c.ville == retards_sub.c.ville,
            meteo_sub.c.mois == retards_sub.c.mois
        ))
        .group_by(meteo_sub.c.ville)
        .all()
    )

    data = []
    for r in results:
        avg_retard = float(r.avg_taux_retard or 0)
        score = max(0, min(100, 100 - avg_retard))
        data.append(ResiliencePoint(
            ville=r.ville,
            avg_trains_annules=round(float(r.avg_annules or 0), 2),
            avg_taux_retard=round(avg_retard, 2),
            nb_jours_intemperies=int(r.nb_mois),
            score_resilience=round(score, 2)
        ))

    # Tri par score décroissant (meilleure résilience en premier)
    data.sort(key=lambda x: x.score_resilience, reverse=True)
    return data


# ─── Indicateur 4 : Heatmap Retards ────────────────────────────────────────

@router.get("/heatmap-retards", response_model=List[HeatmapPoint])
def get_heatmap_retards(
    ville: Optional[str] = Query(None, description="Nom de la ville"),
    db: Session = Depends(get_db)
):
    """
    Taux de retard moyen par mois et jour de semaine, pour heatmap 2D.
    Note: les données SNCF sont mensuelles, donc jour_semaine se réfère
    au premier jour du mois dans dim_temps.
    """
    jours_noms = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']

    query = (
        db.query(
            DimTemps.jour_semaine.label("jour_semaine"),
            DimTemps.mois.label("mois"),
            func.avg(FactMesures.taux_retard).label("avg_taux_retard")
        )
        .join(FactMesures, FactMesures.temps_id == DimTemps.id)
        .join(DimVille, FactMesures.ville_id == DimVille.id)
        .filter(FactMesures.taux_retard.is_not(None))
    )

    if ville:
        query = query.filter(DimVille.nom.ilike(f"%{ville}%"))

    query = query.group_by(DimTemps.jour_semaine, DimTemps.mois).order_by(DimTemps.mois, DimTemps.jour_semaine)

    results = query.all()
    return [
        HeatmapPoint(
            jour_semaine=r.jour_semaine,
            jour_nom=jours_noms[r.jour_semaine] if 0 <= r.jour_semaine < 7 else "?",
            mois=r.mois,
            avg_taux_retard=round(r.avg_taux_retard, 2) if r.avg_taux_retard else None
        )
        for r in results
    ]


# ─── Indicateur 5 : Score Qualité de Vie Territoriale ──────────────────────

@router.get("/score-qualite-vie", response_model=List[ScoreQVTPoint])
def get_score_qualite_vie(db: Session = Depends(get_db)):
    """
    Score composite de qualité de vie par ville (0-100).
    Pondération : Transport 40% + Air 30% + Météo 30%.
    """
    # Moyenne des métriques par ville
    villes = db.query(DimVille).all()
    scores = []

    for v in villes:
        # Transport (taux de retard moyen)
        retard_result = (
            db.query(func.avg(FactMesures.taux_retard))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.taux_retard.is_not(None))
            .scalar()
        )

        # Air quality (NO2 moyen)
        no2_result = (
            db.query(func.avg(FactMesures.no2))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.no2.is_not(None))
            .scalar()
        )

        # Météo (température moyenne)
        temp_result = (
            db.query(func.avg(FactMesures.temperature_moy))
            .filter(FactMesures.ville_id == v.id)
            .filter(FactMesures.temperature_moy.is_not(None))
            .scalar()
        )

        avg_retard = float(retard_result) if retard_result else 0
        avg_no2 = float(no2_result) if no2_result else 0
        avg_temp = float(temp_result) if temp_result else 15

        # Calcul des sous-scores (chacun sur 100)
        # Transport : 100 si 0% de retard, 0 si 30%+ de retard
        score_transport = max(0, min(100, 100 - (avg_retard * 3.33)))

        # Air : 100 si NO2 = 0, 0 si NO2 >= 40 µg/m³ (seuil OMS)
        score_air = max(0, min(100, 100 - (avg_no2 * 2.5)))

        # Météo : optimal autour de 15-20°C, pénalité sinon
        temp_diff = abs(avg_temp - 17.5)
        score_meteo = max(0, min(100, 100 - (temp_diff * 5)))

        # Score total pondéré
        score_total = (score_transport * 0.4) + (score_air * 0.3) + (score_meteo * 0.3)

        scores.append(ScoreQVTPoint(
            ville=v.nom,
            score_total=round(score_total, 1),
            score_transport=round(score_transport, 1),
            score_air=round(score_air, 1),
            score_meteo=round(score_meteo, 1),
            avg_taux_retard=round(avg_retard, 2),
            avg_no2=round(avg_no2, 2),
            avg_temperature=round(avg_temp, 2)
        ))

    scores.sort(key=lambda x: x.score_total, reverse=True)
    return scores
