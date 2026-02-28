import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os

# Create data directory if needed
BASE_DIR = os.path.dirname(__file__)
APP_DIR = os.path.join(BASE_DIR, "app")
FILE_PATH = os.path.join(APP_DIR, "mandi_data.csv")

np.random.seed(42)

crops = ["Tomato", "Onion", "Wheat", "Rice", "Cotton"]
markets = ["Hubli", "Dharwad", "Belgaum", "Bangalore"]

start_date = datetime.today() - timedelta(days=365)

rows = []

for crop in crops:
    base_price = np.random.randint(1000, 3000)
    
    for i in range(365):
        date = start_date + timedelta(days=i)
        price = base_price + np.random.randint(-200, 200)
        arrivals = np.random.randint(50, 500)

        market = np.random.choice(markets)

        rows.append([
            date.strftime("%Y-%m-%d"),
            crop,
            market,
            max(price, 100),
            arrivals
        ])

df = pd.DataFrame(rows, columns=["date", "crop", "market", "price", "arrivals"])

df.to_csv(FILE_PATH, index=False)

print("✅ Synthetic mandi_data.csv generated successfully!")
print(f"Saved at: {FILE_PATH}")