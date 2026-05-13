import requests
import pandas as pd
import logging
from typing import List, Tuple, Optional
from datetime import datetime
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MeteoCollector:
    """
    Collecteur pour Open-Meteo (Historique).
    Ne nécessite pas de clé API.
    """
    
    BASE_URL = "https://archive-api.open-meteo.com/v1/archive"
    
    def __init__(self):
        pass
        
    def fetch_city_data(self, lat: float, lon: float, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        Récupère les données météo journalières pour des coordonnées précises.
        start_date, end_date : format 'YYYY-MM-DD'
        """
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "daily": ["temperature_2m_mean", "precipitation_sum"],
            "timezone": "Europe/Paris"
        }
        
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            daily_data = data.get("daily", {})
            if not daily_data:
                logger.warning(f"Pas de données journalières pour {lat},{lon}")
                return None
                
            df = pd.DataFrame({
                "date": daily_data.get("time", []),
                "temperature_moy": daily_data.get("temperature_2m_mean", []),
                "precipitations": daily_data.get("precipitation_sum", [])
            })
            
            return df
            
        except requests.RequestException as e:
            logger.error(f"Erreur API Open-Meteo: {e}")
            return None

    def collect_for_cities(self, cities: List[Tuple[str, float, float]], start_date: str, end_date: str) -> pd.DataFrame:
        """
        Collecte la météo pour une liste de villes.
        cities: liste de tuples (nom_ville, latitude, longitude)
        """
        all_dfs = []
        
        for nom, lat, lon in cities:
            logger.info(f"Collecte météo pour {nom}...")
            df_city = self.fetch_city_data(lat, lon, start_date, end_date)
            
            if df_city is not None and not df_city.empty:
                df_city['ville'] = nom
                all_dfs.append(df_city)
                
            # Respect du rate limiting d'Open-Meteo
            time.sleep(1)
            
        if not all_dfs:
            return pd.DataFrame()
            
        return pd.concat(all_dfs, ignore_index=True)

if __name__ == "__main__":
    collector = MeteoCollector()
    villes = [
        ("Paris", 48.8566, 2.3522),
        ("Lyon", 45.7578, 4.8320),
        ("Marseille", 43.2965, 5.3698)
    ]
    # df_meteo = collector.collect_for_cities(villes, "2023-01-01", "2023-12-31")
    # print(df_meteo.head())
    # df_meteo.to_csv("../../data/raw/meteo_raw.csv", index=False)
