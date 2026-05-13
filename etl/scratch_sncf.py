import sys
sys.path.append("c:/Users/sorak/.gemini/antigravity/scratch/smart-city-dashboard/etl")
from collectors.sncf import SNCFCollector

collector = SNCFCollector(limit_per_page=5)
df = collector.fetch_page(0, retries=1)
print(df[0] if df else "No data")
