import requests
import pandas as pd
import logging
from typing import List, Tuple, Optional
from datetime import datetime
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AirQualityCollector:
    """
    Collecteur pour Open-Meteo Air Quality API.
    Récupère les concentrations horaires de NO2, PM10 et PM2.5,
    puis les agrège en moyennes journalières.
    Ne nécessite pas de clé API.
    """
    
    BASE_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
    
    def __init__(self):
        pass
        
    def fetch_city_data(self, lat: float, lon: float, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        Récupère les données horaires de qualité de l'air pour des coordonnées précises,
        puis les agrège en moyennes journalières.
        start_date, end_date : format 'YYYY-MM-DD'
        """
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": ["nitrogen_dioxide", "pm10", "pm2_5"],
            "timezone": "Europe/Paris"
        }
        
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            hourly_data = data.get("hourly", {})
            if not hourly_data:
                logger.warning(f"Pas de données horaires air quality pour {lat},{lon}")
                return None
                
            df_hourly = pd.DataFrame({
                "datetime": hourly_data.get("time", []),
                "no2": hourly_data.get("nitrogen_dioxide", []),
                "pm10": hourly_data.get("pm10", []),
                "pm2_5": hourly_data.get("pm2_5", [])
            })
            
            # Conversion en datetime et extraction de la date
            df_hourly['datetime'] = pd.to_datetime(df_hourly['datetime'])
            df_hourly['date'] = df_hourly['datetime'].dt.strftime('%Y-%m-%d')
            
            # Agrégation en moyennes journalières
            df_daily = df_hourly.groupby('date').agg({
                'no2': 'mean',
                'pm10': 'mean',
                'pm2_5': 'mean'
            }).reset_index()
            
            # Arrondir les valeurs pour plus de lisibilité
            df_daily['no2'] = df_daily['no2'].round(2)
            df_daily['pm10'] = df_daily['pm10'].round(2)
            df_daily['pm2_5'] = df_daily['pm2_5'].round(2)
            
            return df_daily
            
        except requests.RequestException as e:
            logger.error(f"Erreur API Open-Meteo Air Quality: {e}")
            return None

    def collect_for_cities(self, cities: List[Tuple[str, float, float]], start_date: str, end_date: str) -> pd.DataFrame:
        """
        Collecte la qualité de l'air pour une liste de villes.
        cities: liste de tuples (nom_ville, latitude, longitude)
        """
        all_dfs = []
        
        for nom, lat, lon in cities:
            logger.info(f"Collecte qualité de l'air pour {nom}...")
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
    collector = AirQualityCollector()
    villes = [
        ("Paris", 48.8566, 2.3522),
        ("Lyon", 45.7578, 4.8320),
        ("Marseille", 43.2965, 5.3698)
    ]
    # df_air = collector.collect_for_cities(villes, "2026-04-01", "2026-05-06")
    # print(df_air.head())
    # print(f"Shape: {df_air.shape}")
