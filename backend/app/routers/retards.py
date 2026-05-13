from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from sqlalchemy import extract, and_

from ..dependencies import get_db
from ..models.domain import FactMesures, DimVille, DimTemps

router = APIRouter(
    prefix="/retards",
    tags=["retards"],
)

class RetardResponse(BaseModel):
    ville: str
    date: str
    total_trains: Optional[int]
    trains_retardes: Optional[int]
    trains_annules: Optional[int]
    taux_retard: Optional[float]

    class Config:
        from_attributes = True

@router.get("/", response_model=List[RetardResponse])
def get_retards(
    ville: str = Query(..., description="Nom de la ville"),
    mois: Optional[str] = Query(None, description="Mois (YYYY-MM)"),
    db: Session = Depends(get_db)
):
    query = (
        db.query(
            DimVille.nom.label("ville"),
            DimTemps.id.label("date"),
            FactMesures.total_trains,
            FactMesures.trains_retardes,
            FactMesures.trains_annules,
            FactMesures.taux_retard
        )
        .join(FactMesures, FactMesures.ville_id == DimVille.id)
        .join(DimTemps, FactMesures.temps_id == DimTemps.id)
        .filter(DimVille.nom.ilike(f"%{ville}%"))
        .filter(FactMesures.total_trains.is_not(None))
    )
    
    if mois:
        query = query.filter(DimTemps.id.startswith(mois))
        
    query = query.order_by(DimTemps.id.asc())
    
    results = query.all()
    if not results:
        return []
    
    return [
        RetardResponse(
            ville=r.ville, date=r.date, 
            total_trains=r.total_trains, trains_retardes=r.trains_retardes,
            trains_annules=r.trains_annules, taux_retard=r.taux_retard
        )
        for r in results
    ]
