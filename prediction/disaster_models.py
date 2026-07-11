import os
import pickle
import json
import numpy as np
from django.conf import settings
from django.core.cache import cache
from .utils import load_quartiers, get_weather_data, get_quartier_risk


class DisasterPredictor:
    """Prédicteur multi-risques avec chargement différé des modèles"""
    
    def __init__(self):
        self._models_loaded = False
        self.models = {
            'inondation': None,
            'eboulement': None,
            'tempete': None
        }
        self.quartiers = None
    
    def _load_models(self):
        """Charge les modèles UNIQUEMENT si nécessaire"""
        if self._models_loaded:
            return
        
        model_dir = os.path.join(settings.BASE_DIR, 'prediction', 'models')
        
        for disaster_type in ['inondation', 'eboulement', 'tempete']:
            model_path = os.path.join(model_dir, f'{disaster_type}_model.pkl')
            if os.path.exists(model_path):
                try:
                    with open(model_path, 'rb') as f:
                        self.models[disaster_type] = pickle.load(f)
                except:
                    self.models[disaster_type] = None
        
        self._models_loaded = True
    
    def _get_quartiers(self):
        """Charge les quartiers en cache"""
        if self.quartiers is None:
            self.quartiers = load_quartiers()
        return self.quartiers
    
    def predict_quartier(self, quartier_nom):
        """Prédit les risques pour un quartier spécifique"""
        # Trouver le quartier
        quartiers = self._get_quartiers()
        quartier = None
        for q in quartiers:
            if q.get('nom', '').lower() == quartier_nom.lower():
                quartier = q
                break
        
        if not quartier:
            return None
        
        lat = quartier.get('lat', 0)
        lng = quartier.get('lng', 0)
        
        # Météo en temps réel
        weather = get_weather_data(lat, lng)
        pluie_mm = weather['pluie_mm']
        vent_kmh = weather['vent_kmh']
        
        # Caractéristiques du quartier
        pente = quartier.get('pente_deg', 2.0)
        altitude = quartier.get('altitude', 100)
        type_sol = quartier.get('type_sol', 'argileux')
        dist_riviere = quartier.get('dist_riviere_m', 500)
        
        # Prédictions
        predictions = self.predict_all(pluie_mm, pente, vent_kmh, altitude, type_sol, dist_riviere)
        
        # Ajouter les infos du quartier
        predictions['quartier'] = quartier_nom
        predictions['region'] = quartier.get('region', 'Inconnue')
        predictions['departement'] = quartier.get('departement', 'Inconnu')
        predictions['population'] = quartier.get('population', 0)
        predictions['zone_risque'] = quartier.get('zone_risque', 'inconnu')
        predictions['pluie_mm'] = round(pluie_mm, 1)
        predictions['vent_kmh'] = round(vent_kmh, 1)
        predictions['pente_deg'] = round(pente, 1)
        predictions['dist_riviere_m'] = dist_riviere
        predictions['altitude'] = altitude
        
        return predictions
    
    def predict_all_quartiers(self):
        """Prédit les risques pour tous les quartiers (avec cache)"""
        cache_key = 'all_quartiers_predictions'
        results = cache.get(cache_key)
        
        if results is not None:
            return results
        
        quartiers = self._get_quartiers()
        results = []
        for q in quartiers[:30]:  # Limité à 30 pour éviter la lenteur
            nom = q.get('nom', '')
            pred = self.predict_quartier(nom)
            if pred:
                results.append(pred)
        
        cache.set(cache_key, results, 600)  # Cache 10 minutes
        return results
    
    def predict_all(self, pluie_mm, pente_deg, vent_kmh, altitude=100, type_sol='argileux', dist_riviere=500):
        """Prédit tous les risques"""
        results = {}
        
        # Facteurs de risque par type de sol
        sol_factors = {
            'argileux': {'eboulement': 1.5, 'inondation': 0.8},
            'sableux': {'eboulement': 0.5, 'inondation': 1.2},
            'rocheux': {'eboulement': 0.2, 'inondation': 0.3}
        }
        sol = sol_factors.get(type_sol, {'eboulement': 1.0, 'inondation': 1.0})
        
        # 1. RISQUE D'INONDATION
        inondation_score = 0
        inondation_score += min(pluie_mm / 100, 1) * 40
        inondation_score += (1 - min(pente_deg / 10, 1)) * 25
        inondation_score += (1 - min(dist_riviere / 1000, 1)) * 25
        inondation_score += (1 - sol['inondation']) * 10
        inondation_score = min(max(inondation_score, 0), 95)
        
        # 2. RISQUE D'ÉBOULEMENT
        eboulement_score = 0
        eboulement_score += min(pente_deg / 15, 1) * 45
        eboulement_score += min(pluie_mm / 80, 1) * 25
        eboulement_score += (altitude / 1600) * 15
        eboulement_score += sol['eboulement'] * 15
        eboulement_score = min(max(eboulement_score, 0), 95)
        
        # 3. RISQUE DE TEMPÊTE
        tempete_score = 0
        tempete_score += min(vent_kmh / 80, 1) * 55
        tempete_score += min(pluie_mm / 60, 1) * 35
        tempete_score += 10
        tempete_score = min(max(tempete_score, 0), 95)
        
        # Score global
        global_score = round(
            (inondation_score * 0.4 + 
             eboulement_score * 0.35 + 
             tempete_score * 0.25),
            1
        )
        
        results['inondation'] = round(inondation_score, 1)
        results['eboulement'] = round(eboulement_score, 1)
        results['tempete'] = round(tempete_score, 1)
        results['global'] = global_score
        
        return results


# Instance globale (chargée au premier appel)
predictor = None

def get_predictor():
    """Récupère l'instance du prédicteur (singleton)"""
    global predictor
    if predictor is None:
        predictor = DisasterPredictor()
    return predictor