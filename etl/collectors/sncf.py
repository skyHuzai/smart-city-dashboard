import requests
import pandas as pd
import logging
from typing import List, Dict, Any, Optional
from requests.exceptions import RequestException
import time

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class SNCFCollector:
    """
    Collecteur pour les données de régularité SNCF via l'API OpenDataSoft.
    Gère la pagination et les erreurs réseaux.
    """
    
    BASE_URL = "https://data.sncf.com/api/explore/v2.1/catalog/datasets/regularite-mensuelle-tgv-aqst/records"
    
    def __init__(self, limit_per_page: int = 100):
        self.limit_per_page = limit_per_page
        
    def fetch_page(self, offset: int, retries: int = 3) -> Optional[List[Dict[str, Any]]]:
        """Récupère une page de résultats avec gestion des retries."""
        params = {
            "limit": self.limit_per_page,
            "offset": offset
        }
        
        for attempt in range(retries):
            try:
                response = requests.get(self.BASE_URL, params=params, timeout=10)
                response.raise_for_status()
                data = response.json()
                return data.get("results", [])
            except RequestException as e:
                logger.warning(f"Erreur lors de l'appel API (tentative {attempt + 1}/{retries}): {e}")
                time.sleep(2 ** attempt) # Exponential backoff
                
        logger.error(f"Échec définitif de récupération de la page à l'offset {offset}")
        return None

    def collect_all_data(self) -> pd.DataFrame:
        """
        Collecte l'ensemble des données disponibles en paginant.
        """
        all_results = []
        offset = 0
        
        logger.info("Début de la collecte des données SNCF...")
        
        while True:
            logger.info(f"Récupération des enregistrements {offset} à {offset + self.limit_per_page}...")
            results = self.fetch_page(offset)
            
            if results is None:
                # Si erreur fatale, on s'arrête en retournant ce qu'on a déjà
                break
                
            if not results:
                # Plus de résultats
                break
                
            all_results.extend(results)
            offset += self.limit_per_page
            
            # Pause pour ne pas surcharger l'API
            time.sleep(0.5)
            
        logger.info(f"Collecte terminée. {len(all_results)} enregistrements récupérés.")
        
        # Conversion en DataFrame Pandas
        df = pd.DataFrame(all_results)
        return self.clean_raw_data(df)
        
    def clean_raw_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Nettoyage basique post-collecte."""
        if df.empty:
            return df
            
        # Sélection des colonnes pertinentes (à adapter selon le vrai schéma de l'API)
        cols_to_keep = [
            'date', 'gare_depart', 'gare_arrivee', 
            'nb_train_prevu', 'nb_annulation',
            'nb_train_retard_arrivee'
        ]
        
        # Ne garder que les colonnes qui existent
        existing_cols = [c for c in cols_to_keep if c in df.columns]
        df_clean = df[existing_cols].copy()
        
        return df_clean

if __name__ == "__main__":
    collector = SNCFCollector(limit_per_page=100)
    # Lancement commenté pour ne pas faire l'appel réel lors de l'exécution automatique
    # df_sncf = collector.collect_all_data()
    # print(df_sncf.head())
    # df_sncf.to_csv("../../data/raw/sncf_raw.csv", index=False)
