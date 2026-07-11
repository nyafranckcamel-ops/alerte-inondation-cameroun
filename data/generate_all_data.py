import pandas as pd
import numpy as np
import random
import os
from datetime import datetime, timedelta

print("🌍 Génération des données pour le Cameroun...")

# Régions du Cameroun
regions = [
    {"nom": "Douala", "region": "Littoral", "lat": 4.0519, "lng": 9.7357, "pente": 1.2, "altitude": 10},
    {"nom": "Yaoundé", "region": "Centre", "lat": 3.8480, "lng": 11.5021, "pente": 2.0, "altitude": 700},
    {"nom": "Bamenda", "region": "Nord-Ouest", "lat": 5.9360, "lng": 10.1500, "pente": 8.0, "altitude": 1600},
    {"nom": "Bafoussam", "region": "Ouest", "lat": 5.4800, "lng": 10.4200, "pente": 12.0, "altitude": 1400},
    {"nom": "Garoua", "region": "Nord", "lat": 9.3000, "lng": 13.4000, "pente": 1.5, "altitude": 300},
    {"nom": "Maroua", "region": "Extrême-Nord", "lat": 10.5900, "lng": 14.3200, "pente": 1.0, "altitude": 300},
    {"nom": "Ngaoundéré", "region": "Adamaoua", "lat": 7.3200, "lng": 13.5800, "pente": 3.0, "altitude": 1100},
    {"nom": "Bertoua", "region": "Est", "lat": 4.5800, "lng": 13.6800, "pente": 2.5, "altitude": 700},
    {"nom": "Ebolowa", "region": "Sud", "lat": 2.9000, "lng": 11.1500, "pente": 4.0, "altitude": 600},
    {"nom": "Buéa", "region": "Sud-Ouest", "lat": 4.1500, "lng": 9.2300, "pente": 15.0, "altitude": 500},
    {"nom": "Kribi", "region": "Sud", "lat": 2.9400, "lng": 9.9000, "pente": 1.5, "altitude": 5},
    {"nom": "Limbe", "region": "Sud-Ouest", "lat": 4.0200, "lng": 9.2100, "pente": 8.0, "altitude": 100},
    {"nom": "Edéa", "region": "Littoral", "lat": 3.8000, "lng": 10.1300, "pente": 1.8, "altitude": 20},
    {"nom": "Kumbo", "region": "Nord-Ouest", "lat": 6.2000, "lng": 10.6600, "pente": 10.0, "altitude": 1700}
]

# Génération des données
np.random.seed(42)
random.seed(42)

data = []
for _ in range(2000):
    r = random.choice(regions)
    
    pluie = np.random.gamma(2, 20)
    pente = max(0.5, r["pente"] + np.random.normal(0, 1.5))
    vent = np.random.gamma(2, 15)
    
    # Inondation
    inondation_score = 0.6 * min(pluie / 100, 1) + 0.3 * (1 - min(pente / 10, 1))
    inondation = 1 if inondation_score + np.random.normal(0, 0.08) > 0.5 else 0
    
    # Éboulement
    eboulement_score = 0.4 * min(pente / 15, 1) + 0.3 * min(pluie / 80, 1) + 0.1 * (r["altitude"] / 1700)
    eboulement = 1 if eboulement_score + np.random.normal(0, 0.08) > 0.5 else 0
    
    # Tempête
    tempete_score = 0.5 * min(vent / 80, 1) + 0.3 * min(pluie / 60, 1)
    tempete = 1 if tempete_score + np.random.normal(0, 0.08) > 0.5 else 0
    
    data.append({
        'date': (datetime.now() - timedelta(days=random.randint(0, 365))).strftime('%Y-%m-%d'),
        'quartier': r["nom"],
        'region': r["region"],
        'lat': r["lat"],
        'lng': r["lng"],
        'pluie_mm': round(pluie, 1),
        'pente_deg': round(pente, 1),
        'vent_kmh': round(vent, 1),
        'altitude': r["altitude"],
        'inondation': inondation,
        'eboulement': eboulement,
        'tempete': tempete,
        'inondation_score': round(inondation_score * 100, 1),
        'eboulement_score': round(eboulement_score * 100, 1),
        'tempete_score': round(tempete_score * 100, 1)
    })

df = pd.DataFrame(data)

# Sauvegarde
csv_path = os.path.join(os.path.dirname(__file__), 'all_disasters_data.csv')
df.to_csv(csv_path, index=False)

print(f"✅ Généré {len(df)} enregistrements pour le Cameroun")
print(f"📁 Fichier sauvegardé : {csv_path}")
print("\nAperçu des données :")
print(df.head())