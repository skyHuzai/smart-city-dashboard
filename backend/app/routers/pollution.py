from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import extract, and_
from datetime import datetime

from ..dependencies import get_db
from ..models.domain import FactMesures, DimVille, DimTemps

router = APIRouter(
    prefix="/pollution",
    tags=["pollution"],
    responses={404: {"description": "Non trouvé"}},
)

class PollutionResponse(BaseModel):
    ville: str
    date: str
    no2: Optional[float]
    pm10: Optional[float]
    pm2_5: Optional[float]
    temperature_moy: Optional[float]
    precipitations: Optional[float]

    class Config:
        from_attributes = True

@router.get("/", response_model=List[PollutionResponse])
def get_pollution(
    ville: str = Query(..., description="Nom de la ville"),
    date_debut: str = Query(..., description="Date de début (YYYY-MM)"),
    date_fin: str = Query(..., description="Date de fin (YYYY-MM)"),
    db: Session = Depends(get_db)
):
    """
    Récupère l'historique de la pollution et météo pour une ville donnée 
    sur une période spécifiée.
    """
    query = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.id.label("date"),
            FactMesures.no2,
            FactMesures.pm10,
            FactMesures.pm2_5,
            FactMesures.temperature_moy,
            FactMesures.precipitations
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(DimVille.nom.ilike(f"%{ville}%"))
        .filter(DimTemps.id >= date_debut)
        .filter(DimTemps.id <= date_fin)
        .filter(FactMesures.temperature_moy.is_not(None))
        .order_by(DimTemps.id.asc())
    )
    
    results = query.all()
    if not results:
        return []
    
    return [
        PollutionResponse(
            ville=r.ville, date=r.date, 
            no2=r.no2, pm10=r.pm10, pm2_5=r.pm2_5,
            temperature_moy=r.temperature_moy, precipitations=r.precipitations
        )
        for r in results
    ]
