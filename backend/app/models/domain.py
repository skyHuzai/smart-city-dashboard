from sqlalchemy import Column, Integer, String, Float, Boolean, Date, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from .base import Base

class DimVille(Base):
    __tablename__ = 'dim_ville'
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, index=True, nullable=False)
    region = Column(String)
    lat = Column(Float)
    lon = Column(Float)
    population = Column(Integer)
    
    mesures = relationship("FactMesures", back_populates="ville")

class DimTemps(Base):
    __tablename__ = 'dim_temps'
    id = Column(String, primary_key=True) # Format YYYY-MM ou YYYY-MM-DD
    date = Column(Date, nullable=False)
    annee = Column(Integer)
    mois = Column(Integer)
    semaine = Column(Integer)
    jour_semaine = Column(Integer)
    is_weekend = Column(Boolean)
    is_ferie = Column(Boolean)

    mesures = relationship("FactMesures", back_populates="temps")

class DimSource(Base):
    __tablename__ = 'dim_source'
    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    url = Column(String)
    type = Column(String) # sncf, meteo, airquality
    
    mesures = relationship("FactMesures", back_populates="source")

class FactMesures(Base):
    """
    Table centrale des faits (Schéma en étoile).
    
    Exemples de requêtes SQL d'analyse clés :
    
    -- 1. Corrélation Pluie / Retards (SNCF + Météo)
    SELECT v.nom, t.annee, t.mois, AVG(m.precipitations) as avg_pluie, AVG(m.taux_retard) as avg_retard
    FROM fact_mesures m
    JOIN dim_ville v ON m.ville_id = v.id
    JOIN dim_temps t ON m.temps_id = t.id
    GROUP BY v.nom, t.annee, t.mois;
    
    -- 2. Agrégats Temporels (Saisonnalité pollution)
    SELECT t.mois, AVG(m.no2) as avg_no2, AVG(m.pm10) as avg_pm10
    FROM fact_mesures m
    JOIN dim_temps t ON m.temps_id = t.id
    GROUP BY t.mois
    ORDER BY t.mois;
    
    -- 3. Top Villes Résilientes (Trafic maintenu malgré intempéries)
    SELECT v.nom, AVG(m.trains_annules) as avg_annules
    FROM fact_mesures m
    JOIN dim_ville v ON m.ville_id = v.id
    WHERE m.precipitations > 10
    GROUP BY v.nom
    ORDER BY avg_annules ASC
    LIMIT 10;
    """
    __tablename__ = 'fact_mesures'
    
    id = Column(Integer, primary_key=True, index=True)
    ville_id = Column(Integer, ForeignKey('dim_ville.id'), nullable=False)
    temps_id = Column(String, ForeignKey('dim_temps.id'), nullable=False)
    source_id = Column(Integer, ForeignKey('dim_source.id'), nullable=False)
    
    # Indicateurs (regroupés dans la table de faits pour simplifier)
    # SNCF
    total_trains = Column(Integer, nullable=True)
    trains_retardes = Column(Integer, nullable=True)
    trains_annules = Column(Integer, nullable=True)
    taux_retard = Column(Float, nullable=True)
    
    # Météo
    temperature_moy = Column(Float, nullable=True)
    precipitations = Column(Float, nullable=True)
    
    # Qualité de l'air
    no2 = Column(Float, nullable=True)
    pm10 = Column(Float, nullable=True)
    pm2_5 = Column(Float, nullable=True)
    
    # Historisation et traçabilité
    date_ingestion = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    ville = relationship("DimVille", back_populates="mesures")
    temps = relationship("DimTemps", back_populates="mesures")
    source = relationship("DimSource", back_populates="mesures")
