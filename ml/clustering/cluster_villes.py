"""
Clustering K-Means des villes selon leurs profils multi-dimensionnels.

Ce module :
1. Se connecte à la base PostgreSQL (données réelles)
2. Calcule les profils agrégés par ville (transport, air, météo)
3. Normalise les features avec StandardScaler
4. Applique K-Means clustering (k optimal par silhouette score)
5. Exporte les résultats (labels, centres, métriques)

Utilisation :
    python cluster_villes.py
"""

import pandas as pd
import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
import os
import json
import logging
from sqlalchemy import create_engine

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/smart_city")
MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "models")


class VilleClusteringPipeline:
    """
    Pipeline K-Means pour segmenter les villes en profils similaires.

    Features utilisées :
    - avg_taux_retard : performance transport (moyenne du taux de retard)
    - avg_trains_annules : nombre moyen de trains annulés
    - avg_no2 : qualité de l'air (concentration NO2 moyenne)
    - avg_pm10 : particules fines PM10
    - avg_pm2_5 : particules fines PM2.5
    - avg_temperature : température moyenne
    - avg_precipitations : précipitations moyennes
    - variabilite_retard : écart-type du taux de retard (stabilité)

    Résultat :
    - Cluster labels pour chaque ville
    - Profils de clusters (centres normalisés et bruts)
    - Silhouette score
    """

    FEATURE_COLS = [
        'avg_taux_retard', 'avg_trains_annules',
        'avg_no2', 'avg_pm10', 'avg_pm2_5',
        'avg_temperature', 'avg_precipitations',
        'variabilite_retard'
    ]

    CLUSTER_NAMES = {
        # Noms attribués dynamiquement selon les profils
        'eco_performant': 'Éco-Performante',
        'urbain_dense': 'Urbaine Dense',
        'modere': 'Modérée',
        'critique': 'Zone Critique',
    }

    def __init__(self):
        os.makedirs(MODEL_DIR, exist_ok=True)
        self.engine = create_engine(DATABASE_URL)
        self.scaler = StandardScaler()
        self.results = {}

    def load_city_profiles(self) -> pd.DataFrame:
        """Charge les profils agrégés par ville depuis PostgreSQL."""
        logger.info("Chargement des profils de villes...")

        query = """
            SELECT
                v.id as ville_id,
                v.nom as ville_nom,
                v.region,
                v.population,
                v.lat,
                v.lon,
                -- Transport
                COALESCE(AVG(CASE WHEN s.type = 'sncf' THEN f.taux_retard END), 0) as avg_taux_retard,
                COALESCE(AVG(CASE WHEN s.type = 'sncf' THEN f.trains_annules END), 0) as avg_trains_annules,
                COALESCE(STDDEV(CASE WHEN s.type = 'sncf' THEN f.taux_retard END), 0) as variabilite_retard,
                -- Air Quality
                COALESCE(AVG(CASE WHEN s.type = 'airquality' THEN f.no2 END), 0) as avg_no2,
                COALESCE(AVG(CASE WHEN s.type = 'airquality' THEN f.pm10 END), 0) as avg_pm10,
                COALESCE(AVG(CASE WHEN s.type = 'airquality' THEN f.pm2_5 END), 0) as avg_pm2_5,
                -- Météo
                COALESCE(AVG(CASE WHEN s.type = 'meteo' THEN f.temperature_moy END), 0) as avg_temperature,
                COALESCE(AVG(CASE WHEN s.type = 'meteo' THEN f.precipitations END), 0) as avg_precipitations
            FROM dim_ville v
            LEFT JOIN fact_mesures f ON f.ville_id = v.id
            LEFT JOIN dim_source s ON f.source_id = s.id
            GROUP BY v.id, v.nom, v.region, v.population, v.lat, v.lon
            HAVING COUNT(f.id) > 0
            ORDER BY v.nom
        """

        df = pd.read_sql(query, self.engine)
        logger.info(f"  → {len(df)} villes chargées")

        for col in self.FEATURE_COLS:
            if col in df.columns:
                logger.info(f"    {col:25s}: mean={df[col].mean():.2f}, std={df[col].std():.2f}")

        return df

    def find_optimal_k(self, X_scaled: np.ndarray, max_k: int = 6) -> int:
        """Trouve le k optimal par silhouette score."""
        logger.info("Recherche du k optimal...")

        max_k = min(max_k, len(X_scaled) - 1)  # k < n_samples
        if max_k < 2:
            logger.warning("Pas assez de villes pour le clustering (min 3 requises)")
            return 2

        scores = {}
        for k in range(2, max_k + 1):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X_scaled)
            score = silhouette_score(X_scaled, labels)
            scores[k] = score
            logger.info(f"    k={k}: silhouette={score:.4f}")

        best_k = max(scores, key=scores.get)
        logger.info(f"  → k optimal = {best_k} (silhouette = {scores[best_k]:.4f})")
        return best_k

    def assign_cluster_names(self, df: pd.DataFrame, cluster_centers: np.ndarray,
                             feature_cols: list) -> dict:
        """
        Attribue des noms significatifs aux clusters selon leurs profils.
        Analyse les centres de clusters pour déterminer le profil dominant.
        """
        names = {}
        n_clusters = len(cluster_centers)

        # Indices des features clés
        retard_idx = feature_cols.index('avg_taux_retard') if 'avg_taux_retard' in feature_cols else None
        no2_idx = feature_cols.index('avg_no2') if 'avg_no2' in feature_cols else None

        for i in range(n_clusters):
            center = cluster_centers[i]

            # Classifier selon les valeurs normalisées
            retard_z = center[retard_idx] if retard_idx is not None else 0
            no2_z = center[no2_idx] if no2_idx is not None else 0

            if retard_z < -0.3 and no2_z < -0.3:
                names[i] = "Éco-Performante"
            elif retard_z > 0.5 and no2_z > 0.3:
                names[i] = "Zone Critique"
            elif no2_z > 0.3:
                names[i] = "Urbaine Dense"
            elif retard_z > 0.3:
                names[i] = "Transport Fragile"
            elif retard_z < 0 and no2_z >= -0.3:
                names[i] = "Équilibrée"
            else:
                names[i] = f"Modérée ({i+1})"

        return names

    def run_clustering(self):
        """Pipeline complet de clustering."""
        logger.info("=" * 60)
        logger.info("PIPELINE CLUSTERING K-MEANS — Profils de Villes")
        logger.info("=" * 60)

        # 1. Chargement
        df = self.load_city_profiles()

        if len(df) < 3:
            logger.error(f"Pas assez de villes ({len(df)}). Minimum 3 requises.")
            return

        # 2. Préparation des features
        available_features = [f for f in self.FEATURE_COLS if f in df.columns]
        X = df[available_features].fillna(0).values

        # 3. Normalisation
        X_scaled = self.scaler.fit_transform(X)
        logger.info(f"  → Features normalisées : {available_features}")

        # 4. K optimal
        best_k = self.find_optimal_k(X_scaled)

        # 5. Clustering final
        logger.info(f"\nClustering K-Means (k={best_k})...")
        kmeans = KMeans(n_clusters=best_k, random_state=42, n_init=10)
        labels = kmeans.fit_predict(X_scaled)
        final_silhouette = silhouette_score(X_scaled, labels)

        df['cluster'] = labels

        # 6. Nommer les clusters
        cluster_names = self.assign_cluster_names(df, kmeans.cluster_centers_, available_features)
        df['cluster_name'] = df['cluster'].map(cluster_names)

        # 7. Résultats détaillés
        logger.info("\n" + "=" * 50)
        logger.info("RÉSULTATS DU CLUSTERING")
        logger.info("=" * 50)

        for cluster_id in sorted(df['cluster'].unique()):
            cluster_villes = df[df['cluster'] == cluster_id]
            name = cluster_names.get(cluster_id, f"Cluster {cluster_id}")
            logger.info(f"\n  📌 {name} (cluster {cluster_id}) — {len(cluster_villes)} villes :")
            for _, row in cluster_villes.iterrows():
                logger.info(f"     • {row['ville_nom']} ({row['region']})")
            logger.info(f"     Profil moyen :")
            for feat in available_features:
                logger.info(f"       {feat:25s}: {cluster_villes[feat].mean():.2f}")

        logger.info(f"\n  Silhouette Score : {final_silhouette:.4f}")

        # 8. Préparer les résultats pour export
        self.results = {
            "n_clusters": best_k,
            "silhouette_score": round(final_silhouette, 4),
            "features": available_features,
            "villes": [],
            "cluster_profiles": {}
        }

        for _, row in df.iterrows():
            self.results["villes"].append({
                "ville_id": int(row['ville_id']),
                "ville_nom": row['ville_nom'],
                "region": row['region'],
                "population": int(row['population']) if pd.notna(row['population']) else None,
                "lat": float(row['lat']) if pd.notna(row['lat']) else None,
                "lon": float(row['lon']) if pd.notna(row['lon']) else None,
                "cluster": int(row['cluster']),
                "cluster_name": row['cluster_name'],
                "features": {f: round(float(row[f]), 4) for f in available_features}
            })

        for cluster_id in sorted(df['cluster'].unique()):
            cluster_data = df[df['cluster'] == cluster_id]
            name = cluster_names.get(cluster_id, f"Cluster {cluster_id}")
            self.results["cluster_profiles"][str(cluster_id)] = {
                "name": name,
                "n_villes": len(cluster_data),
                "villes": cluster_data['ville_nom'].tolist(),
                "center": {
                    f: round(float(kmeans.cluster_centers_[cluster_id][i]), 4)
                    for i, f in enumerate(available_features)
                },
                "avg_values": {
                    f: round(float(cluster_data[f].mean()), 4)
                    for f in available_features
                }
            }

        # 9. Sauvegarde
        self.save_results()

        logger.info("\n" + "=" * 60)
        logger.info("PIPELINE CLUSTERING TERMINÉ")
        logger.info("=" * 60)

        return self.results

    def save_results(self):
        """Sauvegarde les résultats du clustering."""
        # Métriques
        metrics_path = os.path.join(MODEL_DIR, "clustering_metrics.json")
        with open(metrics_path, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        logger.info(f"  ✓ Résultats sauvegardés dans {metrics_path}")

        # Scaler (pour pouvoir normaliser de nouvelles villes)
        import joblib
        scaler_path = os.path.join(MODEL_DIR, "clustering_scaler.pkl")
        joblib.dump(self.scaler, scaler_path)
        logger.info(f"  ✓ Scaler sauvegardé dans {scaler_path}")


if __name__ == "__main__":
    pipeline = VilleClusteringPipeline()
    pipeline.run_clustering()
