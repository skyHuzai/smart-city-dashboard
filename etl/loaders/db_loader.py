import os
import pandas as pd
from sqlalchemy import create_engine

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@db:5432/smart_city")

class DBLoader:
    def __init__(self):
        self.engine = create_engine(DATABASE_URL)
        
    def load_dim_ville(self, df_villes: pd.DataFrame):
        with self.engine.connect() as conn:
            existing_villes = pd.read_sql("SELECT nom FROM dim_ville", conn)
            df_new = df_villes[~df_villes['nom'].isin(existing_villes['nom'])]
            if not df_new.empty:
                df_new.to_sql('dim_ville', con=conn, if_exists='append', index=False)
                conn.commit()
                print(f"Inserted {len(df_new)} new cities.")
                
    def load_dim_temps(self, df_temps: pd.DataFrame):
        with self.engine.connect() as conn:
            existing_temps = pd.read_sql("SELECT id FROM dim_temps", conn)
            df_new = df_temps[~df_temps['id'].isin(existing_temps['id'])]
            if not df_new.empty:
                df_new.to_sql('dim_temps', con=conn, if_exists='append', index=False)
                conn.commit()
                print(f"Inserted {len(df_new)} new dates.")
                
    def load_fact_mesures(self, df_facts: pd.DataFrame):
        df_facts = df_facts.copy()
        if 'date_ingestion' not in df_facts.columns:
            df_facts['date_ingestion'] = pd.Timestamp.now()
        with self.engine.connect() as conn:
            df_facts.to_sql('fact_mesures', con=conn, if_exists='append', index=False)
            conn.commit()
            print(f"Inserted {len(df_facts)} new facts.")
            
    def get_or_create_source(self, nom: str, url: str, type_source: str) -> int:
        with self.engine.connect() as conn:
            df_source = pd.read_sql(f"SELECT id FROM dim_source WHERE type='{type_source}'", conn)
            if not df_source.empty:
                return int(df_source.iloc[0]['id'])
            
            # Create new
            df_new = pd.DataFrame([{"nom": nom, "url": url, "type": type_source}])
            df_new.to_sql('dim_source', con=conn, if_exists='append', index=False)
            conn.commit()
            
            # Query again to get the inserted id
            df_source = pd.read_sql(f"SELECT id FROM dim_source WHERE type='{type_source}'", conn)
            return int(df_source.iloc[0]['id'])
