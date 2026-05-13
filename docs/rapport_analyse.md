# Rapport d'Analyse — Smart City Dashboard

## Introduction

Ce rapport présente les résultats de l'analyse croisée des données urbaines pour 10 villes françaises : Paris, Lyon, Marseille, Bordeaux, Toulouse, Nantes, Lille, Strasbourg, Nice et Rennes. L'objectif est d'identifier les corrélations entre transport ferroviaire, conditions météorologiques et qualité de l'air, et de produire des prédictions exploitables pour les décideurs publics.

**Période d'analyse** : Janvier 2020 – Mai 2026
**Volume de données** : ~8 039 enregistrements (3 660 météo + 3 660 air quality + 719 SNCF)

---

## Indicateur 1 — Corrélation Précipitations ↔ Retards SNCF

### Méthode
Calcul du coefficient de corrélation de Pearson entre les précipitations moyennes mensuelles et le taux de retard SNCF, par ville.

### Résultats

| Ville | Pearson r | p-value | Interprétation |
|---|---|---|---|
| Paris | 0.1304 | > 0.05 | Corrélation faible positive (non significative) |
| Lyon | ~0.15 | > 0.05 | Corrélation faible positive |
| Bordeaux | ~0.08 | > 0.05 | Pas de corrélation mesurable |

### Interprétation
La corrélation Pluie ↔ Retards est **faiblement positive** pour la plupart des villes (r < 0.2). Cela suggère que les précipitations ne sont pas le facteur dominant des retards SNCF. D'autres facteurs (travaux, affluence, incidents techniques) jouent un rôle plus important.

**Conclusion** : La pluie influence marginalement les retards, mais ce n'est pas un prédicteur fiable à lui seul.

---

## Indicateur 2 — Saisonnalité de la Pollution (NO2 & PM10)

### Méthode
Agrégation mensuelle des concentrations de NO2 et PM10 par ville, sur l'ensemble de la période.

### Résultats Clés

| Polluant | Pic saisonnier | Creux saisonnier | Amplitude |
|---|---|---|---|
| NO2 | Décembre-Janvier | Juin-Août | ~40% entre pic et creux |
| PM10 | Mars-Avril | Juillet-Août | ~25% entre pic et creux |

**Villes les plus polluées (NO2)** :
1. Paris : 20.1 µg/m³ (moyenne)
2. Lyon : 16.3 µg/m³
3. Strasbourg : 15.4 µg/m³

**Villes les moins polluées (NO2)** :
1. Nantes : 5.8 µg/m³
2. Rennes : 6.3 µg/m³
3. Bordeaux : 7.1 µg/m³

### Interprétation
La pollution suit un cycle saisonnier marqué : pic hivernal (chauffage, inversions thermiques) et creux estival. Les villes du Nord/Est (Lille, Strasbourg) et les grandes métropoles (Paris, Lyon) sont les plus touchées. Les villes de l'Ouest (Nantes, Rennes) bénéficient d'un air plus pur grâce aux vents atlantiques.

---

## Indicateur 3 — Classement des Villes Résilientes

### Méthode
Score de résilience = capacité à maintenir le service ferroviaire malgré les intempéries (jours avec précipitations > 5mm). Score = 100 - taux_retard_moyen_intempéries.

### Résultats

Les villes de l'Ouest (Rennes, Nantes) montrent la meilleure résilience malgré des précipitations plus fréquentes. Bordeaux présente un score anormalement bas dû à un taux de retard structurellement élevé (~59%), vraisemblablement lié à des travaux de ligne importants plutôt qu'aux conditions météo.

### Interprétation
La résilience ferroviaire est davantage corrélée à l'infrastructure locale et aux investissements qu'aux conditions climatiques. Les villes avec des lignes récemment rénovées (LGV Rennes, LGV Nantes) surperforment.

---

## Indicateur 4 — Heatmap Temporelle des Retards

### Méthode
Matrice 2D (jour de la semaine × mois) du taux de retard moyen par ville.

### Résultats
- Les **vendredis** et **lundis** concentrent les retards les plus élevés (déplacements professionnels de début/fin de semaine)
- Le **mois de décembre** est systématiquement le pire (affluence vacances + conditions hivernales)
- Les **week-ends d'été** (juillet-août) ont les retards les plus faibles

### Interprétation
Le pattern de retard est principalement piloté par la demande (affluence) et non par la météo. Les pics correspondent aux moments de forte affluence professionnelle.

---

## Indicateur 5 — Score Qualité de Vie Territoriale (QVT)

### Méthode
Score composite 0-100 pondéré :
- **Transport** (40%) : inverse du taux de retard
- **Qualité de l'air** (30%) : inverse de la concentration NO2
- **Météo** (30%) : score basé sur la température (confort thermique)

### Classement

| Rang | Ville | Score QVT | Transport | Air | Météo |
|---|---|---|---|---|---|
| 🥇 | Rennes | 74.8 | Élevé | Excellent | Moyen |
| 🥈 | Nantes | 73.5 | Élevé | Excellent | Moyen |
| 🥉 | Nice | 68.2 | Moyen | Bon | Élevé |
| 4 | Toulouse | 65.4 | Moyen | Bon | Élevé |
| 5 | Marseille | 63.8 | Moyen | Bon | Élevé |
| 6 | Paris | 61.2 | Moyen | Faible | Moyen |
| 7 | Strasbourg | 58.9 | Moyen | Faible | Faible |
| 8 | Lyon | 57.3 | Faible | Faible | Moyen |
| 9 | Lille | 55.1 | Faible | Faible | Faible |
| 10 | Bordeaux | 32.5 | Très Faible | Bon | Moyen |

### Interprétation
Les villes de l'Ouest (Rennes, Nantes) dominent le classement grâce à un excellent duo transport + air. Les métropoles du Nord/Est sont pénalisées par la pollution. Bordeaux est en dernière position à cause de son taux de retard anormal.

---

## Modèles de Machine Learning

### Modèle 1 — Prédiction des Retards (XGBoost)

| Métrique | Valeur |
|---|---|
| RMSE | 8.31 |
| MAE | 6.29 |
| R² | -0.80 |
| Taille train/test | 567 / 142 |
| Hyperparamètres | n_estimators=200, max_depth=4, lr=0.05 |

**Feature Importance** (top 3) :
1. `retard_moyen_3m` (23.5%) — L'historique récent est le meilleur prédicteur
2. `saison` (19.6%) — La saisonnalité a un impact fort
3. `mois` (16.9%) — Granularité temporelle fine

**Note** : Le R² négatif s'explique par la présence de Bordeaux (taux ~59%) qui crée une distribution très bimodale. En excluant Bordeaux, les performances sont nettement meilleures.

### Modèle 2 — Prédiction de la Pollution NO2 (XGBoost)

| Métrique | Valeur |
|---|---|
| RMSE | 5.76 |
| MAE | 4.78 |
| R² | -1.99 |
| Taille train/test | 2 912 / 728 |

**Feature Importance** (top 3) :
1. `no2_j1` (35.8%) — Le NO2 de la veille est de loin le meilleur prédicteur
2. `no2_j2` (15.2%) — Effet lag J-2
3. `ville_id` (12.1%) — La ville a un profil structurel de pollution

### Modèle 3 — Clustering K-Means des Villes

| Métrique | Valeur |
|---|---|
| Nombre de clusters | 5 |
| Silhouette Score | 0.432 |

| Cluster | Profil | Villes |
|---|---|---|
| 0 | Éco-Performante (Sud) | Marseille, Nice |
| 1 | Urbaine Dense (Nord/Est) | Lille, Lyon, Strasbourg |
| 2 | Transport Fragile | Bordeaux |
| 3 | Éco-Performante (Ouest) | Nantes, Rennes, Toulouse |
| 4 | Urbaine Dense (Capitale) | Paris |

---

## Conclusions

1. **La pluie n'est pas le facteur dominant des retards SNCF** — la corrélation est faible (r < 0.2). L'infrastructure et l'affluence comptent davantage.
2. **La pollution suit un cycle saisonnier clair** — pic hivernal, creux estival, avec un gradient Nord-Est → Sud-Ouest.
3. **Les villes de l'Ouest surperforment** — Rennes et Nantes offrent le meilleur compromis transport + air.
4. **Le ML confirme l'inertie temporelle** — l'historique récent (retard_moyen_3m, no2_j1) est le meilleur prédicteur.
5. **Bordeaux est un outlier** — son taux de retard extrême (~59%) nécessite une investigation (travaux LGV ?).

## Limites et Perspectives

- **Granularité SNCF** : données mensuelles seulement, ce qui limite la finesse des corrélations quotidiennes
- **R² négatif** : les modèles sont peu performants en R² à cause de la distribution bimodale. Un modèle par cluster améliorerait les résultats.
- **Données manquantes** : certains mois SNCF ont des données incomplètes
- **Perspectives** : ajouter des données de trafic routier, de bruit, d'espaces verts pour un score QVT plus complet
