# Choix Techniques — Smart City Dashboard

## 1. Architecture Générale

### Monorepo Multi-Services

| Choix | Alternative | Justification |
|---|---|---|
| **Monorepo** | Multi-repo | Un seul dépôt simplifie le versioning, les dépendances croisées et le CI/CD. Adapté à une équipe restreinte. |
| **Docker Compose** | Kubernetes | K8s serait surdimensionné pour ce projet. Docker Compose offre orchestration suffisante en développement et staging. |
| **5 services** | Monolithe | Séparation des responsabilités (ETL ≠ API ≠ Frontend) avec indépendance de déploiement. |

### Diagramme d'Architecture

```mermaid
graph TD
    subgraph Sources Externes
        A["SNCF Open Data API"]
        B["Open-Meteo Weather API"]
        C["Open-Meteo Air Quality API"]
    end

    subgraph Docker Compose
        D["ETL (Python)"]
        E["PostgreSQL 15"]
        F["Backend (FastAPI)"]
        G["Streamlit Dashboard"]
        H["pgAdmin 4"]
    end

    subgraph Client
        I["React Frontend (Vite)"]
    end

    A -->|HTTP| D
    B -->|HTTP| D
    C -->|HTTP| D
    D -->|SQLAlchemy| E
    F -->|SQLAlchemy| E
    G -->|HTTP| F
    I -->|HTTP REST| F
    H -->|PostgreSQL| E

    style D fill:#f59e0b,color:#000
    style E fill:#3b82f6,color:#fff
    style F fill:#10b981,color:#fff
    style G fill:#ef4444,color:#fff
    style I fill:#8b5cf6,color:#fff
```

---

## 2. Base de Données

### PostgreSQL 15

| Choix | Alternative | Justification |
|---|---|---|
| **PostgreSQL** | MySQL, MongoDB | Types natifs (DATE, FLOAT, BOOLEAN), performances analytiques, index GIN/GiST pour le géospatial futur, support JSON natif. |
| **Schéma en étoile** | 3NF, Flocon | Requêtes analytiques directes (1 JOIN par dimension), pas de hiérarchies complexes nécessitant un flocon. |
| **SQLAlchemy ORM** | Raw SQL, Prisma | ORM mature pour Python, compatible FastAPI (Depends), migration via Alembic. |

### Pourquoi un Schéma en Étoile ?

Le projet est un **data warehouse analytique** (OLAP), pas une application transactionnelle (OLTP). Le schéma en étoile :
- Simplifie les requêtes d'agrégation (GROUP BY, AVG, SUM)
- Minimise le nombre de JOINs (max 3 : fait → ville + temps + source)
- Facilite l'ajout de nouvelles dimensions sans restructurer les faits
- Est le standard en Business Intelligence (Power BI, Tableau)

---

## 3. Backend API

### FastAPI

| Choix | Alternative | Justification |
|---|---|---|
| **FastAPI** | Flask, Django REST | Performances async, documentation Swagger automatique, validation Pydantic, typage natif Python. |
| **Pydantic** | Marshmallow, Dataclasses | Validation des entrées/sorties API, sérialisation JSON native, intégration FastAPI transparente. |
| **CORS ouvert** | Restricted origins | Environnement de développement. En production, restreindre aux domaines autorisés. |

### Structure des Endpoints

```
/villes                              → Liste des 10 villes
/pollution/?ville=X&date_debut=Y     → Données pollution filtrées
/retards/?ville=X                    → Données retards SNCF
/air-quality/?ville=X                → Données qualité de l'air
/indicateurs/correlation-pluie-retards → Corrélation Pearson
/indicateurs/saisonnalite-pollution   → NO2/PM10 par mois
/indicateurs/resilience               → Score résilience
/indicateurs/heatmap-retards          → Heatmap jour × mois
/indicateurs/score-qualite-vie        → Score QVT composite
/predict/retards                      → Prédiction XGBoost retards
/predict/pollution                    → Prédiction XGBoost NO2
/predict/metrics                      → Métriques des modèles ML
/clustering/                          → Résultats K-Means
/clustering/ville/{nom}               → Cluster d'une ville
```

---

## 4. ETL Pipeline

### Collecteurs Python

| Choix | Alternative | Justification |
|---|---|---|
| **Python natif + requests** | Apache Airflow, Luigi | Simplicité. 3 collecteurs avec ~100 lignes chacun. Un scheduler maison suffit. |
| **Pandas** | PySpark, Polars | Volume modeste (~8k lignes). Pandas est le standard pour la manipulation tabulaire. |
| **APScheduler** | Cron, Celery | Intégré dans le container Python, pas de dépendance externe. |

### Pipeline de Nettoyage

1. **Z-Score** : Détection des outliers (|z| > 3) → remplacement par la médiane
2. **Interpolation** : Valeurs manquantes comblées par interpolation linéaire (Pandas `interpolate()`)
3. **Déduplication** : Suppression des doublons sur clé composite `(ville_id, temps_id, source_id)`

---

## 5. Machine Learning

### XGBoost Regressor

| Choix | Alternative | Justification |
|---|---|---|
| **XGBoost** | Random Forest, LSTM, Prophet | Meilleur rapport performance/simplicité pour des données tabulaires. Gère les features catégorielles et numériques. Rapide à entraîner. |
| **Scikit-learn API** | XGBoost natif | Compatible avec les pipelines sklearn (cross-validation, GridSearch). |
| **Joblib (.pkl)** | ONNX, TensorFlow Serving | Sérialisation simple pour des modèles < 1MB. Chargement instantané côté FastAPI. |

### K-Means Clustering

| Choix | Alternative | Justification |
|---|---|---|
| **K-Means** | DBSCAN, Hierarchical | K=5 choisi par analyse du silhouette score. K-Means est adapté aux données normalisées à faible dimensionnalité (8 features, 10 villes). |
| **StandardScaler** | MinMaxScaler | Z-score normalisation pour que toutes les features aient le même poids dans le clustering. |

---

## 6. Frontends

### Streamlit (Dashboard Interne)

| Choix | Alternative | Justification |
|---|---|---|
| **Streamlit** | Dash, Panel | Rapidité de prototypage, widgets natifs, cache intégré, déploiement Docker simple. |
| **Plotly** | Matplotlib, Bokeh | Graphiques interactifs (zoom, hover, export) natifs dans Streamlit. |

### React + Vite (Frontend Public)

| Choix | Alternative | Justification |
|---|---|---|
| **React 18** | Vue, Angular, Svelte | Écosystème dominant, large communauté, composants réutilisables. |
| **Vite** | Create React App, Next.js | Build instantané (ESBuild), HMR ultra-rapide, configuration minimale. |
| **TypeScript** | JavaScript | Typage statique, autocomplétion, détection d'erreurs à la compilation. |
| **Recharts** | Chart.js, D3.js, Nivo | API déclarative React, compatible TypeScript, large gamme de charts (Radar, Scatter, Heatmap). |
| **Leaflet** | Mapbox, Google Maps | Open-source, gratuit, tuiles Carto dark mode, interactivité native. |
| **Lucide React** | Font Awesome, Heroicons | Icônes SVG légères, tree-shakable, cohérentes avec le design system. |
| **CSS vanilla** | Tailwind, Styled Components | Contrôle total sur le design system, variables CSS natives, glassmorphism personnalisé. |

---

## 7. Sécurité et Bonnes Pratiques

| Aspect | Implémentation |
|---|---|
| **Variables d'environnement** | `.env` pour les credentials DB, pas de secrets dans le code |
| **Validation** | Pydantic pour toutes les entrées API |
| **CORS** | Configuré (actuellement `*` en dev) |
| **Rate limiting** | `time.sleep(0.5)` entre les appels API tierces |
| **Idempotence ETL** | Vérification des doublons avant insertion |
| **Cache ML** | Modèles chargés une seule fois en mémoire (`_model_cache`) |
