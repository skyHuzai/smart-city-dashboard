# Architecture Technique — Smart City Dashboard

## 1. Vue d'Ensemble

Le **Smart City Dashboard** est un projet d'analyse de données urbaines structuré en monorepo. Il centralise les données de transport ferroviaire, météo et qualité de l'air pour 10 villes françaises, et les expose via une API REST, un dashboard analytique et une application web publique.

```mermaid
graph TD
    subgraph "Sources de Données"
        S1["🚄 SNCF Open Data<br/>Régularité TGV/Intercités"]
        S2["🌡️ Open-Meteo<br/>Météo historique"]
        S3["🌫️ Open-Meteo Air Quality<br/>NO2, PM10, PM2.5"]
    end

    subgraph "Docker Compose"
        ETL["🔄 ETL Pipeline<br/>Python + Pandas"]
        DB[("🗄️ PostgreSQL 15<br/>Schéma en étoile")]
        API["⚡ FastAPI<br/>API REST + ML"]
        ST["📊 Streamlit<br/>Dashboard interne"]
        PG["🔧 pgAdmin 4"]
    end

    subgraph "Clients"
        REACT["⚛️ React + Vite<br/>Frontend public"]
    end

    S1 -->|HTTP API| ETL
    S2 -->|HTTP API| ETL
    S3 -->|HTTP API| ETL
    ETL -->|SQLAlchemy<br/>INSERT| DB
    API -->|SQLAlchemy<br/>SELECT| DB
    API -->|Joblib<br/>load .pkl| ML["🤖 ML Models<br/>XGBoost + K-Means"]
    ST -->|HTTP REST| API
    REACT -->|HTTP REST| API
    PG -->|PostgreSQL| DB

    style ETL fill:#f59e0b,color:#000
    style DB fill:#3b82f6,color:#fff
    style API fill:#10b981,color:#fff
    style ST fill:#ef4444,color:#fff
    style REACT fill:#8b5cf6,color:#fff
    style ML fill:#ec4899,color:#fff
```

---

## 2. Composants Principaux

| Composant | Technologie | Port | Description |
|---|---|---|---|
| **Base de données** | PostgreSQL 15 | 5432 | Schéma en étoile (dim_ville, dim_temps, dim_source, fact_mesures) |
| **ETL** | Python 3.11 + Pandas | - | Collecte SNCF, Open-Meteo, Air Quality. Nettoyage z-score + interpolation |
| **Backend API** | FastAPI + SQLAlchemy | 8000 | 15 endpoints REST (données, indicateurs, prédictions, clustering) |
| **Dashboard** | Streamlit + Plotly | 8501 | Visualisation interne (5 indicateurs + ML + clustering) |
| **Frontend** | React 18 + Vite + Recharts | 5173 | 6 pages publiques (Dashboard, Carte, Indicateurs, Prédiction, Comparateur, City Details) |
| **ML** | XGBoost + Scikit-learn | - | 2 modèles de prédiction (.pkl) + 1 clustering K-Means |
| **pgAdmin** | pgAdmin 4 | 5050 | Administration de la base de données |

---

## 3. Modèle de Données — Schéma en Étoile

```mermaid
erDiagram
    dim_ville ||--o{ fact_mesures : "ville_id"
    dim_temps ||--o{ fact_mesures : "temps_id"
    dim_source ||--o{ fact_mesures : "source_id"

    dim_ville {
        int id PK
        varchar nom
        varchar region
        float lat
        float lon
        int population
    }

    dim_temps {
        varchar id PK
        date date
        int annee
        int mois
        int jour_semaine
        boolean is_weekend
    }

    dim_source {
        int id PK
        varchar nom
        varchar url
        varchar type
    }

    fact_mesures {
        int id PK
        int ville_id FK
        varchar temps_id FK
        int source_id FK
        float taux_retard
        float temperature_moy
        float precipitations
        float no2
        float pm10
        float pm2_5
        timestamp date_ingestion
    }
```

**Volumétrie** : ~8 039 lignes (3 660 météo journalières + 3 660 air quality journalières + 719 SNCF mensuelles)

---

## 4. Flux de Données (ETL)

```mermaid
flowchart LR
    subgraph Extraction
        C1["sncf.py<br/>SNCF OpenData"]
        C2["meteo.py<br/>Open-Meteo Weather"]
        C3["air_quality.py<br/>Open-Meteo AQ"]
    end

    subgraph Transformation
        M["merge.py<br/>Fusion Pandas"]
        N["Nettoyage<br/>Z-score + Interpolation"]
    end

    subgraph Chargement
        L["db_loader.py<br/>SQLAlchemy INSERT"]
        DB[("PostgreSQL")]
    end

    C1 --> M
    C2 --> M
    C3 --> M
    M --> N
    N --> L
    L --> DB
```

1. **Extraction** : 3 collecteurs HTTP vers les APIs tierces (10 villes × 6 ans de données)
2. **Transformation** : Fusion sur clé `(ville, date)`, nettoyage z-score (|z| > 3 → médiane), interpolation linéaire
3. **Chargement** : INSERT via SQLAlchemy dans le schéma en étoile, avec `date_ingestion` pour traçabilité
4. **Orchestration** : APScheduler dans le container ETL

---

## 5. Machine Learning

| Modèle | Algorithme | Target | Features | RMSE | Export |
|---|---|---|---|---|---|
| Retards SNCF | XGBoost Regressor | taux_retard (mois prochain) | ville, météo, saison, historique 3 mois | 8.31 | `xgboost_retards.pkl` |
| Pollution NO2 | XGBoost Regressor | NO2 (jour suivant) | ville, météo, lag NO2 (J-1, J-2, J-3), saison | 5.76 | `xgboost_pollution.pkl` |
| Clustering | K-Means (k=5) | cluster_id | 8 features agrégées par ville | Silhouette: 0.43 | `clustering_metrics.json` |

Les modèles sont montés dans le container backend via volume Docker (`./ml/models:/app/ml/models`) et chargés à la demande avec cache en mémoire.

---

## 6. API REST — Endpoints

```mermaid
graph LR
    subgraph Données Brutes
        E1["/villes"]
        E2["/pollution/"]
        E3["/retards/"]
        E4["/air-quality/"]
    end

    subgraph Indicateurs
        E5["/indicateurs/correlation-pluie-retards"]
        E6["/indicateurs/saisonnalite-pollution"]
        E7["/indicateurs/resilience"]
        E8["/indicateurs/heatmap-retards"]
        E9["/indicateurs/score-qualite-vie"]
    end

    subgraph ML
        E10["/predict/retards"]
        E11["/predict/pollution"]
        E12["/predict/metrics"]
        E13["/clustering/"]
    end
```

---

## 7. Déploiement

```yaml
# docker-compose.yml — 5 services
db:        PostgreSQL 15 (volume persistant)
pgadmin:   pgAdmin 4 (admin UI)
backend:   FastAPI + Uvicorn (--reload en dev)
etl:       Python scheduler (collecte périodique)
streamlit: Streamlit (dashboard interne)
# + frontend React (npm run dev en local)
```

| Service | Image | Ports | Volumes |
|---|---|---|---|
| db | postgres:15 | 5432 | postgres_data (persistant) |
| pgadmin | dpage/pgadmin4 | 5050 | - |
| backend | Custom (Python 3.11) | 8000 | ./backend, ./ml/models |
| etl | Custom (Python 3.11) | - | ./etl, ./data |
| streamlit | Custom (Python 3.11) | 8501 | ./streamlit_app |
