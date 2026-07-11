import pandas as pd
import pickle
import os
import numpy as np
from django.core.management.base import BaseCommand
from django.conf import settings
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score


class Command(BaseCommand):
    help = 'Entraîne les modèles IA pour les 3 types de catastrophes'

    def handle(self, *args, **options):
        self.stdout.write("🤖 Entraînement des modèles IA...")
        
        # Générer ou charger les données
        data_path = os.path.join(settings.BASE_DIR, 'data', 'all_disasters_data.csv')
        if not os.path.exists(data_path):
            self.stdout.write("📊 Génération des données d'entraînement...")
            df = self._generate_training_data()
        else:
            df = pd.read_csv(data_path)
            self.stdout.write(f"📊 Données chargées : {len(df)} lignes")
        
        # Entraîner les 3 modèles
        self._train_inondation_model(df)
        self._train_eboulement_model(df)
        self._train_tempete_model(df)
        
        self.stdout.write(self.style.SUCCESS("✅ Tous les modèles ont été entraînés avec succès !"))
    
    def _generate_training_data(self):
        """Génère des données d'entraînement pour les 3 catastrophes"""
        np.random.seed(42)
        n_samples = 2000
        
        data = []
        regions = [
            {'nom': 'Douala', 'pente_moy': 1.2, 'altitude': 10},
            {'nom': 'Yaoundé', 'pente_moy': 2.0, 'altitude': 700},
            {'nom': 'Bamenda', 'pente_moy': 8.0, 'altitude': 1600},
            {'nom': 'Bafoussam', 'pente_moy': 12.0, 'altitude': 1400},
            {'nom': 'Buéa', 'pente_moy': 15.0, 'altitude': 500},
        ]
        
        for _ in range(n_samples):
            region = np.random.choice(regions)
            
            # Variables
            pluie = np.random.gamma(2, 20)
            pente = max(0.5, region['pente_moy'] + np.random.normal(0, 2))
            vent = np.random.gamma(2, 15)
            
            # Inondation (dépend de pluie et pente)
            inondation_score = 0.6 * min(pluie / 100, 1) + 0.3 * (1 - min(pente / 10, 1))
            inondation_score = min(max(inondation_score + np.random.normal(0, 0.08), 0), 1)
            inondation = 1 if inondation_score > 0.5 else 0
            
            # Éboulement (dépend de pente, pluie, altitude)
            eboulement_score = 0.4 * min(pente / 15, 1) + 0.3 * min(pluie / 80, 1) + 0.1 * (region['altitude'] / 1600)
            eboulement_score = min(max(eboulement_score + np.random.normal(0, 0.08), 0), 1)
            eboulement = 1 if eboulement_score > 0.5 else 0
            
            # Tempête (dépend de vent, pluie, région côtière)
            tempete_score = 0.5 * min(vent / 80, 1) + 0.3 * min(pluie / 60, 1)
            tempete_score = min(max(tempete_score + np.random.normal(0, 0.08), 0), 1)
            tempete = 1 if tempete_score > 0.5 else 0
            
            data.append({
                'pluie_mm': pluie,
                'pente_deg': pente,
                'vent_kmh': vent,
                'altitude': region['altitude'],
                'region': region['nom'],
                'inondation': inondation,
                'eboulement': eboulement,
                'tempete': tempete
            })
        
        df = pd.DataFrame(data)
        csv_path = os.path.join(settings.BASE_DIR, 'data', 'all_disasters_data.csv')
        df.to_csv(csv_path, index=False)
        self.stdout.write(f"✅ Données générées : {len(df)} lignes")
        return df
    
    def _train_inondation_model(self, df):
        """Entraîne le modèle d'inondation"""
        self.stdout.write("🌊 Entraînement du modèle d'inondation...")
        features = ['pluie_mm', 'pente_deg']
        X = df[features]
        y = df['inondation']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        acc = accuracy_score(y_test, model.predict(X_test))
        self.stdout.write(f"   Précision : {acc:.2f}")
        
        model_path = os.path.join(settings.BASE_DIR, 'prediction', 'models', 'inondation_model.pkl')
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
    
    def _train_eboulement_model(self, df):
        """Entraîne le modèle d'éboulement"""
        self.stdout.write("🏔️ Entraînement du modèle d'éboulement...")
        features = ['pente_deg', 'pluie_mm', 'altitude']
        X = df[features]
        y = df['eboulement']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        acc = accuracy_score(y_test, model.predict(X_test))
        self.stdout.write(f"   Précision : {acc:.2f}")
        
        model_path = os.path.join(settings.BASE_DIR, 'prediction', 'models', 'eboulement_model.pkl')
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
    
    def _train_tempete_model(self, df):
        """Entraîne le modèle de tempête"""
        self.stdout.write("🌪️ Entraînement du modèle de tempête...")
        features = ['vent_kmh', 'pluie_mm']
        X = df[features]
        y = df['tempete']
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        acc = accuracy_score(y_test, model.predict(X_test))
        self.stdout.write(f"   Précision : {acc:.2f}")
        
        model_path = os.path.join(settings.BASE_DIR, 'prediction', 'models', 'tempete_model.pkl')
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)