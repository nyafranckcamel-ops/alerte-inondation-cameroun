import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

# Fixer la graine aléatoire
np.random.seed(42)
random.seed(42)

# Quartiers sensibles de Douala
quartiers = [
    {"nom": "Bépanda", "pente_moyenne": 1.2, "dist_riviere_m": 150, "hist_risque": 0.9},
    {"nom": "Bonabéri", "pente_moyenne": 0.8, "dist_riviere_m": 80, "hist_risque": 0.95},
    {"nom": "Ndogpassi", "pente_moyenne": 2.5, "dist_riviere_m": 300, "hist_risque": 0.7},
    {"nom": "Bonamoussadi", "pente_moyenne": 5.0, "dist_riviere_m": 800, "hist_risque": 0.3},
    {"nom": "Akwa", "pente_moyenne": 4.0, "dist_riviere_m": 600, "hist_risque": 0.4},
    {"nom": "Makepe", "pente_moyenne": 3.2, "dist_riviere_m": 450, "hist_risque": 0.5},
    {"nom": "Logbessou", "pente_moyenne": 1.5, "dist_riviere_m": 200, "hist_risque": 0.85},
    {"nom": "Nzime", "pente_moyenne": 2.0, "dist_riviere_m": 350, "hist_risque": 0.6},
]

# Générer 1000 lignes
data = []
for _ in range(1000):
    q = random.choice(quartiers)
    
    pluie_mm = random.uniform(0, 150)
    pente = q["pente_moyenne"] + random.gauss(0, 0.5)
    dist_riviere = max(10, q["dist_riviere_m"] + random.gauss(0, 80))
    hist_risque = q["hist_risque"] + random.gauss(0, 0.05)
    
    risque_continu = (
        0.6 * min(pluie_mm / 100, 1.0) +
        0.2 * (1 - min(pente / 8, 1.0)) +
        0.2 * (1 - min(dist_riviere / 1000, 1.0))
    )
    risque_continu = risque_continu * (0.7 + 0.3 * hist_risque)
    risque_continu += random.gauss(0, 0.05)
    risque_continu = np.clip(risque_continu, 0, 1)
    
    inondation = 1 if risque_continu > 0.65 else 0
    
    date = datetime.now() - timedelta(days=random.randint(0, 365))
    
    data.append({
        "date": date.strftime("%Y-%m-%d"),
        "quartier": q["nom"],
        "pluie_mm": round(pluie_mm, 1),
        "pente_deg": round(pente, 2),
        "dist_riviere_m": round(dist_riviere, 0),
        "risque_score": round(risque_continu, 3),
        "inondation_oui_non": inondation
    })

df = pd.DataFrame(data)

# Sauvegarder dans le bon dossier
csv_path = os.path.join(os.path.dirname(__file__), "douala_inondations.csv")
df.to_csv(csv_path, index=False)

print(f"✅ Généré {len(df)} enregistrements dans : {csv_path}")
print("\nAperçu des données :")
print(df.head())