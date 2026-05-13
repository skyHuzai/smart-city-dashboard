from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel

from ..dependencies import get_db
from ..models.domain import FactMesures, DimVille, DimTemps, DimSource

router = APIRouter(
    prefix="/air-quality",
    tags=["air-quality"],
    responses={404: {"description": "Non trouvé"}},
)

class AirQualityResponse(BaseModel):
    ville: str
    date: str
    no2: Optional[float]
    pm10: Optional[float]
    pm2_5: Optional[float]

    class Config:
        from_attributes = True

@router.get("/", response_model=List[AirQualityResponse])
def get_air_quality(
    ville: str = Query(..., description="Nom de la ville"),
    date_debut: str = Query(..., description="Date de début (YYYY-MM-DD)"),
    date_fin: str = Query(..., description="Date de fin (YYYY-MM-DD)"),
    db: Session = Depends(get_db)
):
    """
    Récupère l'historique de la qualité de l'air (NO2, PM10, PM2.5)
    pour une ville donnée sur une période spécifiée.
    """
    query = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.id.label("date"),
            FactMesures.no2,
            FactMesures.pm10,
            FactMesures.pm2_5
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(DimVille.nom.ilike(f"%{ville}%"))
        .filter(DimTemps.id >= date_debut)
        .filter(DimTemps.id <= date_fin)
        .filter(FactMesures.no2.is_not(None))
        .order_by(DimTemps.id.asc())
    )
    
    results = query.all()
    if not results:
        return []
    
    return [
        AirQualityResponse(
            ville=r.ville, date=r.date,
            no2=round(r.no2, 2) if r.no2 else None,
            pm10=round(r.pm10, 2) if r.pm10 else None,
            pm2_5=round(r.pm2_5, 2) if r.pm2_5 else None
        )
        for r in results
    ]
