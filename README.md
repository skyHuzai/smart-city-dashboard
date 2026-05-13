# 🏙️ Smart City Dashboard

Projet d'analyse de données urbaines à l'échelle nationale (France), centralisant les données de **transport ferroviaire**, **météo** et **qualité de l'air** pour **10 villes françaises**.

## 🎯 Objectif

Construire un data warehouse et un système d'aide à la décision pour les collectivités locales, en croisant des données multi-sources pour identifier des corrélations, produire des prédictions et classer les villes selon un score de qualité de vie.

## 📊 Sources de Données

| Source | Type | Granularité | Données |
|--------|------|-------------|---------|
| **SNCF Open Data** | Transport | Mensuelle | Régularité TGV/Intercités (retards, annulations) |
| **Open-Meteo** | Météo | Journalière | Température moyenne, précipitations |
| **Open-Meteo Air Quality** | Pollution | Journalière | NO2, PM10, PM2.5 |

**10 villes** : Paris, Lyon, Marseille, Bordeaux, Toulouse, Nantes, Lille, Strasbourg, Nice, Rennes

**~8 039 enregistrements** sur la période 2020-2026

## 🏗️ Architecture

```
smart-city-dashboard/
├── backend/          # API REST (FastAPI + SQLAlchemy)
├── etl/              # Pipeline ETL (Python + Pandas)
├── ml/               # Machine Learning (XGBoost + K-Means)
│   ├── train/        # Scripts d'entraînement
│   ├── models/       # Modèles exportés (.pkl)
│   └── clustering/   # Clustering K-Means
├── streamlit_app/    # Dashboard analytique interne
├── frontend/         # Application React publique (Vite + Recharts)
├── docs/             # Documentation technique
│   ├── architecture.md
│   ├── mcd_mld.md
│   ├── rapport_analyse.md
│   └── choix_techniques.md
├── data/             # Données brutes
└── docker-compose.yml
```

**Stack technique** :
- **Base de données** : PostgreSQL 15 (schéma en étoile)
- **Backend** : FastAPI + Pydantic + SQLAlchemy
- **ETL** : Python 3.11 + Pandas + APScheduler
- **ML** : XGBoost + Scikit-learn + K-Means
- **Dashboard** : Streamlit + Plotly
- **Frontend** : React 18 + TypeScript + Vite + Recharts + Leaflet
- **DevOps** : Docker Compose (5 services)

## 📈 Indicateurs d'Analyse

1. **Corrélation Pluie ↔ Retards** — Scatter plot + coefficient de Pearson
2. **Saisonnalité de la Pollution** — Courbes NO2/PM10 par mois et par ville
3. **Classement Résilience** — Score de maintien du service ferroviaire en intempéries
4. **Heatmap Temporelle** — Matrice jour × mois du taux de retard
5. **Score Qualité de Vie (QVT)** — Score composite 0-100 (Transport 40% + Air 30% + Météo 30%)

## 🤖 Machine Learning

| Modèle | Target | Algorithme | RMSE |
|--------|--------|------------|------|
| Retards SNCF | Taux de retard (mois prochain) | XGBoost Regressor | 8.31 |
| Pollution NO2 | NO2 (jour suivant) | XGBoost Regressor | 5.76 |
| Clustering | Profil de ville | K-Means (k=5) | Silhouette: 0.43 |

## 🚀 Prérequis

- Docker et Docker Compose
- Python 3.11+
- Node.js 20+

## ⚡ Lancement Rapide

```bash
# 1. Cloner et configurer
cp .env.example .env

# 2. Lancer les 5 services Docker (DB, pgAdmin, Backend, ETL, Streamlit)
docker-compose up -d --build

# 3. Lancer le frontend React
cd frontend
npm install
npm run dev
```

## 🌐 Accès aux Services

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend React** | http://localhost:5173 | Application publique (6 pages) |
| **API Swagger** | http://localhost:8000/docs | Documentation interactive de l'API |
| **Streamlit** | http://localhost:8501 | Dashboard analytique interne |
| **pgAdmin** | http://localhost:5050 | Admin DB (admin@admin.com / admin) |

## 📖 Documentation

| Document | Description |
|----------|-------------|
| [Architecture](docs/architecture.md) | Diagrammes Mermaid, composants, flux de données |
| [MCD / MLD](docs/mcd_mld.md) | Modèle conceptuel et logique, dictionnaire de données |
| [Rapport d'Analyse](docs/rapport_analyse.md) | Résultats des 5 indicateurs, ML, conclusions |
| [Choix Techniques](docs/choix_techniques.md) | Justification de chaque technologie |

## 📄 Licence

Projet académique — Données publiques (SNCF Open Data, Open-Meteo).
