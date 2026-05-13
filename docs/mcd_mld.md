# Modélisation Conceptuelle et Logique des Données

## 1. Modèle Conceptuel de Données (MCD)

Le MCD décrit les entités métier et leurs associations, indépendamment de l'implémentation technique.

```mermaid
erDiagram
    VILLE ||--o{ MESURE : "génère"
    TEMPS ||--o{ MESURE : "date de"
    SOURCE ||--o{ MESURE : "provient de"

    VILLE {
        int id PK
        string nom
        string region
        float latitude
        float longitude
        int population
    }

    TEMPS {
        string id PK "YYYY-MM ou YYYY-MM-DD"
        date date
        int annee
        int mois
        int semaine
        int jour_semaine
        boolean is_weekend
        boolean is_ferie
    }

    SOURCE {
        int id PK
        string nom
        string url
        string type "sncf | meteo | airquality"
    }

    MESURE {
        int id PK
        int ville_id FK
        string temps_id FK
        int source_id FK
        int total_trains "nullable"
        int trains_retardes "nullable"
        int trains_annules "nullable"
        float taux_retard "nullable"
        float temperature_moy "nullable"
        float precipitations "nullable"
        float no2 "nullable"
        float pm10 "nullable"
        float pm2_5 "nullable"
        datetime date_ingestion
    }
```

### Cardinalités

| Association | Cardinalité | Description |
|---|---|---|
| VILLE → MESURE | 1,N | Une ville possède zéro ou plusieurs mesures |
| TEMPS → MESURE | 1,N | Une date temporelle peut avoir plusieurs mesures (une par ville × source) |
| SOURCE → MESURE | 1,N | Une source produit de nombreuses mesures |
| MESURE → VILLE | N,1 | Chaque mesure est liée à exactement une ville |
| MESURE → TEMPS | N,1 | Chaque mesure est liée à exactement une période |
| MESURE → SOURCE | N,1 | Chaque mesure provient d'exactement une source |

---

## 2. Modèle Logique de Données (MLD) — Schéma en Étoile

Le MLD implémente un **schéma en étoile** (star schema) optimisé pour l'analyse OLAP. La table de faits centrale (`fact_mesures`) est entourée de tables de dimensions (`dim_*`).

```mermaid
erDiagram
    dim_ville ||--o{ fact_mesures : ""
    dim_temps ||--o{ fact_mesures : ""
    dim_source ||--o{ fact_mesures : ""

    dim_ville {
        INTEGER id PK "SERIAL"
        VARCHAR nom "NOT NULL, INDEX"
        VARCHAR region
        FLOAT lat
        FLOAT lon
        INTEGER population
    }

    dim_temps {
        VARCHAR id PK "ex: 2024-03 ou 2024-03-15"
        DATE date "NOT NULL"
        INTEGER annee
        INTEGER mois
        INTEGER semaine
        INTEGER jour_semaine "0=Lundi, 6=Dimanche"
        BOOLEAN is_weekend
        BOOLEAN is_ferie
    }

    dim_source {
        INTEGER id PK "SERIAL"
        VARCHAR nom "NOT NULL"
        VARCHAR url
        VARCHAR type "sncf | meteo | airquality"
    }

    fact_mesures {
        INTEGER id PK "SERIAL"
        INTEGER ville_id FK "NOT NULL → dim_ville.id"
        VARCHAR temps_id FK "NOT NULL → dim_temps.id"
        INTEGER source_id FK "NOT NULL → dim_source.id"
        INTEGER total_trains "SNCF - trains prévus"
        INTEGER trains_retardes "SNCF - trains en retard"
        INTEGER trains_annules "SNCF - trains annulés"
        FLOAT taux_retard "SNCF - pourcentage de retard"
        FLOAT temperature_moy "Météo - degrés Celsius"
        FLOAT precipitations "Météo - mm par jour"
        FLOAT no2 "Air - dioxyde d azote µg/m3"
        FLOAT pm10 "Air - particules fines µg/m3"
        FLOAT pm2_5 "Air - particules très fines µg/m3"
        TIMESTAMP date_ingestion "DEFAULT NOW"
    }
```

### Justification du Schéma en Étoile

| Critère | Choix | Justification |
|---|---|---|
| **Type de schéma** | Étoile (Star Schema) | Requêtes analytiques simples avec JOINs directs entre faits et dimensions. Pas de hiérarchies complexes nécessitant un flocon. |
| **Granularité** | Journalière (météo/air) et Mensuelle (SNCF) | Compromis entre précision et volume. La table de faits unifie les deux granularités. |
| **Clé temporelle** | VARCHAR (YYYY-MM ou YYYY-MM-DD) | Permet de mixer des données mensuelles (SNCF) et journalières (météo) dans la même table. |
| **Colonnes nullables** | Oui (mesures spécifiques par source) | Une ligne SNCF n'a pas de `no2`, une ligne météo n'a pas de `taux_retard`. Les colonnes non-remplies sont NULL. |
| **Index** | Sur `ville_id`, `temps_id`, `nom` | Optimise les requêtes de filtrage par ville et par période. |

---

## 3. Dictionnaire de Données

### Table `dim_ville` — Dimension géographique

| Colonne | Type | Contrainte | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO | Identifiant unique de la ville |
| `nom` | VARCHAR | NOT NULL, INDEX | Nom de la ville (Paris, Lyon, etc.) |
| `region` | VARCHAR | | Région administrative |
| `lat` | FLOAT | | Latitude GPS |
| `lon` | FLOAT | | Longitude GPS |
| `population` | INTEGER | | Population de la ville (INSEE) |

### Table `dim_temps` — Dimension temporelle

| Colonne | Type | Contrainte | Description |
|---|---|---|---|
| `id` | VARCHAR | PK | Clé composite YYYY-MM ou YYYY-MM-DD |
| `date` | DATE | NOT NULL | Date complète |
| `annee` | INTEGER | | Année (2020-2025) |
| `mois` | INTEGER | | Mois (1-12) |
| `semaine` | INTEGER | | Numéro de semaine ISO |
| `jour_semaine` | INTEGER | | 0=Lundi, 6=Dimanche |
| `is_weekend` | BOOLEAN | | True si samedi ou dimanche |
| `is_ferie` | BOOLEAN | | True si jour férié français |

### Table `dim_source` — Dimension des sources de données

| Colonne | Type | Contrainte | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO | Identifiant de la source |
| `nom` | VARCHAR | NOT NULL | Nom lisible (ex: "SNCF Open Data") |
| `url` | VARCHAR | | URL de l'API source |
| `type` | VARCHAR | | Type : `sncf`, `meteo`, `airquality` |

### Table `fact_mesures` — Table de faits centrale

| Colonne | Type | Contrainte | Description |
|---|---|---|---|
| `id` | INTEGER | PK, AUTO | Identifiant unique |
| `ville_id` | INTEGER | FK → dim_ville, NOT NULL | Ville associée |
| `temps_id` | VARCHAR | FK → dim_temps, NOT NULL | Période associée |
| `source_id` | INTEGER | FK → dim_source, NOT NULL | Source de données |
| `total_trains` | INTEGER | NULLABLE | Nombre de trains prévus (SNCF) |
| `trains_retardes` | INTEGER | NULLABLE | Nombre de trains en retard (SNCF) |
| `trains_annules` | INTEGER | NULLABLE | Nombre de trains annulés (SNCF) |
| `taux_retard` | FLOAT | NULLABLE | Pourcentage de retard (0-100%) |
| `temperature_moy` | FLOAT | NULLABLE | Température moyenne en °C |
| `precipitations` | FLOAT | NULLABLE | Précipitations en mm/jour |
| `no2` | FLOAT | NULLABLE | Dioxyde d'azote en µg/m³ |
| `pm10` | FLOAT | NULLABLE | Particules fines PM10 en µg/m³ |
| `pm2_5` | FLOAT | NULLABLE | Particules très fines PM2.5 en µg/m³ |
| `date_ingestion` | TIMESTAMP | DEFAULT NOW | Date/heure d'insertion en base |

---

## 4. Volumétrie

| Table | Lignes | Fréquence d'insertion |
|---|---|---|
| `dim_ville` | 10 | Statique (initialisation) |
| `dim_temps` | ~2 200 | Statique (2020-2026, journalier + mensuel) |
| `dim_source` | 3 | Statique |
| `fact_mesures` | ~8 039 | ~7 320 journalières (météo + air) + ~719 mensuelles (SNCF) |

---

## 5. Requêtes SQL Clés

### Corrélation Pluie ↔ Retards
```sql
SELECT v.nom, t.mois,
       AVG(m.precipitations) AS avg_precip,
       AVG(m.taux_retard) AS avg_retard
FROM fact_mesures m
JOIN dim_ville v ON m.ville_id = v.id
JOIN dim_temps t ON m.temps_id = t.id
WHERE m.precipitations IS NOT NULL AND m.taux_retard IS NOT NULL
GROUP BY v.nom, t.mois
ORDER BY v.nom, t.mois;
```

### Saisonnalité de la Pollution
```sql
SELECT v.nom, t.mois,
       AVG(m.no2) AS avg_no2,
       AVG(m.pm10) AS avg_pm10
FROM fact_mesures m
JOIN dim_ville v ON m.ville_id = v.id
JOIN dim_temps t ON m.temps_id = t.id
WHERE m.no2 IS NOT NULL
GROUP BY v.nom, t.mois
ORDER BY t.mois;
```

### Score de Résilience (service maintenu malgré intempéries)
```sql
SELECT v.nom,
       100 - AVG(m.taux_retard) AS score_resilience
FROM fact_mesures m
JOIN dim_ville v ON m.ville_id = v.id
WHERE m.precipitations > 5
  AND m.taux_retard IS NOT NULL
GROUP BY v.nom
ORDER BY score_resilience DESC;
```
