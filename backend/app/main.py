from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import pollution, retards, indicateurs, air_quality, predict, clustering

from .database import engine
from .models.base import Base
from .models.domain import DimVille
from .dependencies import get_db
from sqlalchemy.orm import Session
from fastapi import Depends

# Create tables if they don't exist
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Smart City Dashboard API",
    description="""
    API REST pour l'analyse des données urbaines (mobilité, qualité de l'air, météo).
    
    ## Sources de données
    - **SNCF Open Data** : Régularité mensuelle des TGV/Intercités
    - **Open-Meteo** : Données météo journalières (température, précipitations)
    - **Open-Meteo Air Quality** : Qualité de l'air (NO2, PM10, PM2.5)
    
    ## Indicateurs d'analyse
    - Corrélation Pluie ↔ Retards (coefficient de Pearson)
    - Saisonnalité de la Pollution (NO2/PM10 par mois)
    - Classement des Villes Résilientes
    - Heatmap Temporelle des Retards
    - Score Qualité de Vie Territoriale (composite)
    - Prédiction ML du taux de retard (XGBoost)
    """,
    version="2.0.0"
)

# Configuration CORS pour autoriser le frontend React
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # À restreindre en production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pollution.router)
app.include_router(retards.router)
app.include_router(indicateurs.router)
app.include_router(air_quality.router)
app.include_router(predict.router)
app.include_router(clustering.router)

@app.get("/")
def read_root():
    return {"message": "Bienvenue sur l'API Smart City Dashboard v2.0. Allez sur /docs pour voir la documentation Swagger."}

@app.get("/villes")
def get_villes(db: Session = Depends(get_db)):
    villes = db.query(DimVille).all()
    return [{"id": v.id, "nom": v.nom, "lat": v.lat, "lon": v.lon, "region": v.region, "population": v.population} for v in villes]
