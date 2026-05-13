import schedule
import time
import logging
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

from collectors.sncf import SNCFCollector
from collectors.meteo import MeteoCollector
from collectors.air_quality import AirQualityCollector
from loaders.db_loader import DBLoader

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Configuration des villes ───────────────────────────────────────────────
VILLES_DATA = [
    {"nom": "Paris",      "region": "Île-de-France",               "lat": 48.8566, "lon": 2.3522,  "population": 2161000},
    {"nom": "Lyon",       "region": "Auvergne-Rhône-Alpes",        "lat": 45.7578, "lon": 4.8320,  "population": 522969},
    {"nom": "Marseille",  "region": "Provence-Alpes-Côte d'Azur",  "lat": 43.2965, "lon": 5.3698,  "population": 870731},
    {"nom": "Bordeaux",   "region": "Nouvelle-Aquitaine",          "lat": 44.8378, "lon": -0.5792, "population": 259809},
    {"nom": "Toulouse",   "region": "Occitanie",                   "lat": 43.6047, "lon": 1.4442,  "population": 493465},
    {"nom": "Nantes",     "region": "Pays de la Loire",            "lat": 47.2184, "lon": -1.5536, "population": 320732},
    {"nom": "Lille",      "region": "Hauts-de-France",             "lat": 50.6292, "lon": 3.0573,  "population": 236234},
    {"nom": "Strasbourg", "region": "Grand Est",                   "lat": 48.5734, "lon": 7.7521,  "population": 284677},
    {"nom": "Nice",       "region": "Provence-Alpes-Côte d'Azur",  "lat": 43.7102, "lon": 7.2620,  "population": 342669},
    {"nom": "Rennes",     "region": "Bretagne",                    "lat": 48.1173, "lon": -1.6778, "population": 222485},
]

VILLES_COORDS = [(v["nom"], v["lat"], v["lon"]) for v in VILLES_DATA]


def clean_data_with_pandas(df: pd.DataFrame, source_name: str) -> pd.DataFrame:
    """
    Pipeline de nettoyage Pandas (requis par l'énoncé).
    - Suppression des doublons
    - Détection et suppression des valeurs aberrantes (z-score > 3)
    - Interpolation des valeurs manquantes par ville
    """
    if df.empty:
        return df

    logger.info(f"[Pandas] Nettoyage des données {source_name} ({len(df)} lignes)...")
    df = df.copy()

    # 1. Suppression des doublons
    before = len(df)
    df = df.drop_duplicates()
    dupes = before - len(df)
    if dupes:
        logger.info(f"  → {dupes} doublons supprimés")

    # 2. Détection des valeurs aberrantes via z-score
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_cols:
        if df[col].notna().sum() > 5:  # Besoin d'assez de valeurs pour un z-score fiable
            z_scores = np.abs((df[col] - df[col].mean()) / df[col].std())
            outliers = z_scores > 3
            n_outliers = outliers.sum()
            if n_outliers > 0:
                df.loc[outliers, col] = np.nan
                logger.info(f"  → {n_outliers} valeurs aberrantes (z>3) dans '{col}' remplacées par NaN")

    # 3. Interpolation des valeurs manquantes par ville
    if 'ville' in df.columns and len(numeric_cols) > 0:
        for col in numeric_cols:
            na_before = df[col].isna().sum()
            df[col] = df.groupby('ville')[col].transform(
                lambda group: group.interpolate(method='linear', limit_direction='both')
            )
            na_filled = na_before - df[col].isna().sum()
            if na_filled > 0:
                logger.info(f"  → {na_filled} NaN interpolés dans '{col}'")

    logger.info(f"[Pandas] Nettoyage {source_name} terminé ({len(df)} lignes)")
    return df


def job():
    logger.info("=" * 60)
    logger.info("Démarrage du job ETL complet...")
    logger.info("=" * 60)
    
    loader = DBLoader()
    
    # ─── Étape 1 : Charger les villes (dim_ville) ──────────────────────────
    logger.info("[1/6] Chargement des villes...")
    df_villes = pd.DataFrame(VILLES_DATA)
    loader.load_dim_ville(df_villes)
    
    # Récupérer le mapping ville_id depuis la DB
    villes_db = pd.read_sql("SELECT id, nom FROM dim_ville", loader.engine)
    ville_id_map = dict(zip(villes_db.nom, villes_db.id))
    logger.info(f"  → {len(ville_id_map)} villes en base : {list(ville_id_map.keys())}")
    
    # ─── Étape 2 : Collecte Météo (365 derniers jours) ─────────────────────
    logger.info("[2/6] Collecte des données météo (1 an)...")
    meteo_collector = MeteoCollector()
    end_date = datetime.now().strftime("%Y-%m-%d")
    start_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")
    
    df_meteo = meteo_collector.collect_for_cities(VILLES_COORDS, start_date, end_date)
    
    if not df_meteo.empty:
        # Nettoyage Pandas
        df_meteo = clean_data_with_pandas(df_meteo, "Météo")
        
        # Préparer dim_temps
        dates_unique = df_meteo['date'].unique()
        df_temps = pd.DataFrame({'date': pd.to_datetime(dates_unique)})
        df_temps['id'] = df_temps['date'].dt.strftime("%Y-%m-%d")
        df_temps['annee'] = df_temps['date'].dt.year
        df_temps['mois'] = df_temps['date'].dt.month
        df_temps['semaine'] = df_temps['date'].dt.isocalendar().week
        df_temps['jour_semaine'] = df_temps['date'].dt.dayofweek
        df_temps['is_weekend'] = df_temps['jour_semaine'] >= 5
        df_temps['is_ferie'] = False  # Simplification
        loader.load_dim_temps(df_temps)
        
        # Source Météo
        source_meteo_id = loader.get_or_create_source("Open-Meteo", "https://open-meteo.com", "meteo")
            
        # Préparer les faits météo
        df_facts_meteo = df_meteo.copy()
        df_facts_meteo['ville_id'] = df_facts_meteo['ville'].map(ville_id_map)
        df_facts_meteo['temps_id'] = pd.to_datetime(df_facts_meteo['date']).dt.strftime("%Y-%m-%d")
        df_facts_meteo['source_id'] = source_meteo_id
        
        cols_meteo = ['ville_id', 'temps_id', 'source_id', 'temperature_moy', 'precipitations']
        df_valid = df_facts_meteo[cols_meteo].dropna(subset=['ville_id'])
        loader.load_fact_mesures(df_valid)
        logger.info(f"  ✓ {len(df_valid)} lignes météo chargées.")
    else:
        logger.warning("  ✗ Aucune donnée météo collectée.")
        
    # ─── Étape 3 : Collecte Qualité de l'Air (30 derniers jours) ───────────
    logger.info("[3/6] Collecte des données de qualité de l'air (NO2, PM10, PM2.5)...")
    air_collector = AirQualityCollector()
    
    df_air = air_collector.collect_for_cities(VILLES_COORDS, start_date, end_date)
    
    if not df_air.empty:
        # Nettoyage Pandas
        df_air = clean_data_with_pandas(df_air, "Air Quality")
        
        # S'assurer que les dates sont dans dim_temps (déjà fait par météo normalement)
        dates_unique_air = df_air['date'].unique()
        df_temps_air = pd.DataFrame({'date': pd.to_datetime(dates_unique_air)})
        df_temps_air['id'] = df_temps_air['date'].dt.strftime("%Y-%m-%d")
        df_temps_air['annee'] = df_temps_air['date'].dt.year
        df_temps_air['mois'] = df_temps_air['date'].dt.month
        df_temps_air['semaine'] = df_temps_air['date'].dt.isocalendar().week
        df_temps_air['jour_semaine'] = df_temps_air['date'].dt.dayofweek
        df_temps_air['is_weekend'] = df_temps_air['jour_semaine'] >= 5
        df_temps_air['is_ferie'] = False
        loader.load_dim_temps(df_temps_air)
        
        # Source Air Quality
        source_air_id = loader.get_or_create_source("Open-Meteo Air Quality", "https://air-quality-api.open-meteo.com", "airquality")
        
        # Préparer les faits air quality
        df_facts_air = df_air.copy()
        df_facts_air['ville_id'] = df_facts_air['ville'].map(ville_id_map)
        df_facts_air['temps_id'] = pd.to_datetime(df_facts_air['date']).dt.strftime("%Y-%m-%d")
        df_facts_air['source_id'] = source_air_id
        
        cols_air = ['ville_id', 'temps_id', 'source_id', 'no2', 'pm10', 'pm2_5']
        df_valid_air = df_facts_air[cols_air].dropna(subset=['ville_id'])
        loader.load_fact_mesures(df_valid_air)
        logger.info(f"  ✓ {len(df_valid_air)} lignes qualité de l'air chargées.")
    else:
        logger.warning("  ✗ Aucune donnée de qualité de l'air collectée.")
        
    # ─── Étape 4 : Collecte SNCF ───────────────────────────────────────────
    logger.info("[4/6] Collecte des données SNCF (régularité TGV)...")
    sncf_collector = SNCFCollector(limit_per_page=100)
    df_sncf = sncf_collector.collect_all_data()
    
    if df_sncf is not None and not df_sncf.empty:
        # Filtrer SNCF depuis 2020 uniquement
        df_sncf = df_sncf[df_sncf['date'] >= '2020-01']
        logger.info(f"  → {len(df_sncf)} enregistrements SNCF depuis 2020")
        
        # Mapper les gares vers les villes connues
        def map_sncf_city(gare):
            if not isinstance(gare, str):
                return None
            gare_upper = gare.upper()
            city_keywords = {
                "PARIS": "Paris", "LYON": "Lyon", "MARSEILLE": "Marseille",
                "BORDEAUX": "Bordeaux", "TOULOUSE": "Toulouse", "NANTES": "Nantes",
                "LILLE": "Lille", "STRASBOURG": "Strasbourg", "NICE": "Nice",
                "RENNES": "Rennes"
            }
            for keyword, city in city_keywords.items():
                if keyword in gare_upper:
                    return city
            return None
            
        df_sncf['ville'] = df_sncf['gare_depart'].apply(map_sncf_city)
        df_sncf = df_sncf.dropna(subset=['ville'])
        logger.info(f"  → {len(df_sncf)} enregistrements SNCF après mapping villes")
        
        if not df_sncf.empty:
            # Nettoyage Pandas
            df_sncf = clean_data_with_pandas(df_sncf, "SNCF")
            
            # Préparer dim_temps pour SNCF (format date = YYYY-MM)
            dates_unique_sncf = df_sncf['date'].unique()
            df_temps_sncf = pd.DataFrame({'date_str': dates_unique_sncf})
            df_temps_sncf['date'] = pd.to_datetime(df_temps_sncf['date_str'] + '-01')
            df_temps_sncf['id'] = df_temps_sncf['date_str']  # YYYY-MM
            df_temps_sncf['annee'] = df_temps_sncf['date'].dt.year
            df_temps_sncf['mois'] = df_temps_sncf['date'].dt.month
            df_temps_sncf['semaine'] = df_temps_sncf['date'].dt.isocalendar().week
            df_temps_sncf['jour_semaine'] = df_temps_sncf['date'].dt.dayofweek
            df_temps_sncf['is_weekend'] = False
            df_temps_sncf['is_ferie'] = False
            loader.load_dim_temps(df_temps_sncf.drop(columns=['date_str']))
            
            # Source SNCF
            source_sncf_id = loader.get_or_create_source("SNCF Open Data", "https://data.sncf.com", "sncf")
            
            # Agrégation par date et ville (somme des trains de toutes les gares d'une même ville)
            df_grouped = df_sncf.groupby(['date', 'ville']).agg({
                'nb_train_prevu': 'sum',
                'nb_train_retard_arrivee': 'sum',
                'nb_annulation': 'sum'
            }).reset_index()
            
            # Calcul du taux de retard
            df_grouped['taux_retard'] = (df_grouped['nb_train_retard_arrivee'] / df_grouped['nb_train_prevu']) * 100.0
            df_grouped['taux_retard'] = df_grouped['taux_retard'].fillna(0).round(2)
            
            df_grouped['ville_id'] = df_grouped['ville'].map(ville_id_map)
            df_grouped['temps_id'] = df_grouped['date']
            df_grouped['source_id'] = source_sncf_id
            
            # Renommer les colonnes pour matcher le schéma DB
            df_grouped = df_grouped.rename(columns={
                'nb_train_prevu': 'total_trains',
                'nb_train_retard_arrivee': 'trains_retardes',
                'nb_annulation': 'trains_annules'
            })
            
            cols_sncf = ['ville_id', 'temps_id', 'source_id', 'total_trains', 'trains_retardes', 'trains_annules', 'taux_retard']
            df_valid_sncf = df_grouped[cols_sncf].dropna(subset=['ville_id'])
            loader.load_fact_mesures(df_valid_sncf)
            logger.info(f"  ✓ {len(df_valid_sncf)} lignes SNCF chargées.")
    else:
        logger.warning("  ✗ Aucune donnée SNCF collectée.")
    
    # ─── Étape 5 : Jointure multi-sources (Analyse Pandas) ─────────────────
    logger.info("[5/6] Jointure et analyse multi-sources (Pandas)...")
    try:
        with loader.engine.connect() as conn:
            # Charger toutes les données depuis la DB pour analyse croisée
            df_all = pd.read_sql("""
                SELECT 
                    v.nom as ville,
                    t.id as date,
                    t.annee, t.mois, t.jour_semaine, t.is_weekend,
                    f.temperature_moy, f.precipitations,
                    f.no2, f.pm10, f.pm2_5,
                    f.total_trains, f.trains_retardes, f.trains_annules, f.taux_retard,
                    s.type as source_type
                FROM fact_mesures f
                JOIN dim_ville v ON f.ville_id = v.id
                JOIN dim_temps t ON f.temps_id = t.id
                JOIN dim_source s ON f.source_id = s.id
            """, conn)
            
        logger.info(f"  → {len(df_all)} lignes chargées pour analyse")
        logger.info(f"  → Sources : {df_all['source_type'].value_counts().to_dict()}")
        logger.info(f"  → Villes  : {df_all['ville'].nunique()} villes uniques")
        logger.info(f"  → Période : {df_all['date'].min()} → {df_all['date'].max()}")
        
        # Statistiques par ville
        stats = df_all.groupby('ville').agg({
            'temperature_moy': 'mean',
            'no2': 'mean',
            'taux_retard': 'mean'
        }).round(2)
        logger.info(f"  → Statistiques par ville :\n{stats.to_string()}")
        
    except Exception as e:
        logger.warning(f"  ✗ Analyse croisée échouée: {e}")
    
    # ─── Étape 6 : Résumé ──────────────────────────────────────────────────
    logger.info("[6/6] Résumé final")
    try:
        with loader.engine.connect() as conn:
            counts = pd.read_sql("SELECT s.type, COUNT(*) as nb FROM fact_mesures f JOIN dim_source s ON f.source_id = s.id GROUP BY s.type", conn)
            logger.info(f"  → Données en base :\n{counts.to_string(index=False)}")
    except Exception as e:
        logger.warning(f"  Impossible de lire les stats finales: {e}")
    
    logger.info("=" * 60)
    logger.info("Job ETL terminé avec succès !")
    logger.info("=" * 60)

# Run once immediately on startup, then schedule hourly
job()
schedule.every(1).hours.do(job)

if __name__ == "__main__":
    logger.info("Starting ETL scheduler...")
    while True:
        schedule.run_pending()
        time.sleep(1)
