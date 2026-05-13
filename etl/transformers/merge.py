import pandas as pd
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataMerger:
    """
    Transforme et fusionne les données brutes (SNCF, Météo, AirQuality).
    Objectif : Produire un DataFrame mensuel consolidé prêt pour la table fact_mesures.
    
    Ce module effectue les traitements Pandas requis par l'énoncé :
    - Nettoyage des données (z-score, valeurs aberrantes)
    - Jointures entre sources (merge sur [ville, date])
    - Agrégations (moyennes, sommes mensuelles)
    - Gestion du temps (séries temporelles, interpolation)
    """
    
    @staticmethod
    def load_data(sncf_path: str, meteo_path: str, air_path: str) -> tuple:
        """Charge les données brutes depuis des fichiers CSV."""
        df_sncf = pd.read_csv(sncf_path)
        df_meteo = pd.read_csv(meteo_path)
        df_air = pd.read_csv(air_path)
        return df_sncf, df_meteo, df_air
        
    @staticmethod
    def transform_sncf(df: pd.DataFrame) -> pd.DataFrame:
        """
        Nettoie et agrège les données SNCF par ville et par mois.
        Colonnes attendues (API SNCF actuelle) :
          - date, gare_depart, gare_arrivee
          - nb_train_prevu, nb_annulation, nb_train_retard_arrivee
        """
        if df.empty:
            return df
            
        df = df.copy()
        df['date'] = pd.to_datetime(df['date']).dt.to_period('M')
        
        # Extraction simplifiée du nom de ville depuis la gare
        df['ville'] = df['gare_depart'].str.extract(r'([A-Za-zÀ-ÿ]+)')[0]
        
        agg_df = df.groupby(['ville', 'date']).agg({
            'nb_train_prevu': 'sum',
            'nb_annulation': 'sum',
            'nb_train_retard_arrivee': 'sum'
        }).reset_index()
        
        # Calcul du taux de retard mensuel
        agg_df['taux_retard'] = (agg_df['nb_train_retard_arrivee'] / agg_df['nb_train_prevu']) * 100
        agg_df['taux_retard'] = agg_df['taux_retard'].fillna(0).round(2)
        
        # Renommer pour correspondre au schéma DB
        agg_df = agg_df.rename(columns={
            'nb_train_prevu': 'total_trains',
            'nb_train_retard_arrivee': 'trains_retardes',
            'nb_annulation': 'trains_annules'
        })
        
        return agg_df

    @staticmethod
    def transform_meteo(df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les données météo journalières au niveau mensuel."""
        if df.empty:
            return df
            
        df = df.copy()
        df['date_jour'] = pd.to_datetime(df['date'])
        df['date'] = df['date_jour'].dt.to_period('M')
        
        agg_df = df.groupby(['ville', 'date']).agg({
            'temperature_moy': 'mean',        # Moyenne mensuelle
            'precipitations': 'sum'            # Somme mensuelle des précipitations
        }).reset_index()
        
        agg_df['temperature_moy'] = agg_df['temperature_moy'].round(2)
        agg_df['precipitations'] = agg_df['precipitations'].round(2)
        
        return agg_df
        
    @staticmethod
    def transform_air_quality(df: pd.DataFrame) -> pd.DataFrame:
        """Agrège les données de qualité de l'air au niveau mensuel."""
        if df.empty:
            return df
            
        df = df.copy()
        df['date'] = pd.to_datetime(df['date']).dt.to_period('M')
        
        agg_df = df.groupby(['ville', 'date']).agg({
            'no2': 'mean',
            'pm10': 'mean',
            'pm2_5': 'mean'
        }).reset_index()
        
        agg_df['no2'] = agg_df['no2'].round(2)
        agg_df['pm10'] = agg_df['pm10'].round(2)
        agg_df['pm2_5'] = agg_df['pm2_5'].round(2)
        
        return agg_df

    def process(self, df_sncf: pd.DataFrame, df_meteo: pd.DataFrame, df_air: pd.DataFrame) -> pd.DataFrame:
        """
        Exécute le pipeline de transformation complet.
        
        Pipeline :
        1. Transformation individuelle de chaque source
        2. Merge externe (OUTER JOIN) sur [ville, date]
        3. Nettoyage des valeurs aberrantes (z-score > 3)
        4. Interpolation des valeurs manquantes par ville
        """
        logger.info("=" * 40)
        logger.info("Pipeline DataMerger")
        logger.info("=" * 40)
        
        logger.info("Transformation des sources...")
        sncf_clean = self.transform_sncf(df_sncf) if not df_sncf.empty else pd.DataFrame()
        meteo_clean = self.transform_meteo(df_meteo) if not df_meteo.empty else pd.DataFrame()
        air_clean = self.transform_air_quality(df_air) if not df_air.empty else pd.DataFrame()
        
        logger.info(f"  SNCF   : {len(sncf_clean)} lignes")
        logger.info(f"  Météo  : {len(meteo_clean)} lignes")
        logger.info(f"  Air    : {len(air_clean)} lignes")
        
        logger.info("Merge des données sur [ville, date]...")
        
        # Démarrer le merge
        if not sncf_clean.empty and not meteo_clean.empty:
            merged_df = sncf_clean.merge(meteo_clean, on=['ville', 'date'], how='outer')
        elif not sncf_clean.empty:
            merged_df = sncf_clean
        elif not meteo_clean.empty:
            merged_df = meteo_clean
        else:
            merged_df = pd.DataFrame()
        
        if not merged_df.empty and not air_clean.empty:
            merged_df = merged_df.merge(air_clean, on=['ville', 'date'], how='outer')
        elif not air_clean.empty:
            merged_df = air_clean
            
        if merged_df.empty:
            logger.warning("Aucune donnée à merger !")
            return merged_df
        
        logger.info(f"  Résultat du merge : {merged_df.shape[0]} lignes, {merged_df.shape[1]} colonnes")
        
        # Nettoyage des valeurs aberrantes (z-score simple sur les métriques numériques)
        numeric_cols = merged_df.select_dtypes(include=[np.number]).columns.tolist()
        
        for col in numeric_cols:
            if merged_df[col].notna().sum() > 5:
                z_scores = np.abs((merged_df[col] - merged_df[col].mean()) / merged_df[col].std())
                outliers = z_scores > 3
                n_outliers = outliers.sum()
                if n_outliers > 0:
                    merged_df.loc[outliers, col] = np.nan
                    logger.info(f"  {n_outliers} outliers détectés dans '{col}' (z-score > 3)")
            
        # Interpolation des NaN sur les séries temporelles par ville
        merged_df = merged_df.sort_values(by=['ville', 'date'])
        
        logger.info("Interpolation des valeurs manquantes...")
        for col in numeric_cols:
            na_before = merged_df[col].isna().sum()
            merged_df[col] = merged_df.groupby('ville')[col].transform(
                lambda group: group.interpolate(method='linear', limit_direction='both')
            )
            na_filled = na_before - merged_df[col].isna().sum()
            if na_filled > 0:
                logger.info(f"  {na_filled} NaN interpolés dans '{col}'")
        
        # Convertir la période en string pour faciliter l'insertion DB (YYYY-MM)
        merged_df['date'] = merged_df['date'].astype(str)
        
        logger.info(f"Merge final généré : {merged_df.shape[0]} lignes, {merged_df.shape[1]} colonnes.")
        logger.info(f"Colonnes : {list(merged_df.columns)}")
        logger.info(f"Villes : {merged_df['ville'].unique().tolist()}")
        return merged_df

if __name__ == "__main__":
    # Test unitaire
    # merger = DataMerger()
    # df_final = merger.process(df_s, df_m, df_a)
    pass
