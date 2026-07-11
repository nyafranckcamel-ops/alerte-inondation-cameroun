import os
import json
import requests
import hashlib
from math import radians, sin, cos, sqrt, atan2
from django.conf import settings
from django.core.cache import cache

# Cache des données (durée : 1 heure)
CACHE_TIMEOUT = 3600


def is_in_cameroon(lat, lng):
    """Vérifie si les coordonnées sont au Cameroun"""
    bounds = settings.CAMEROUN_BOUNDS
    return (bounds['min_lat'] <= lat <= bounds['max_lat'] and 
            bounds['min_lng'] <= lng <= bounds['max_lng'])


def distance_haversine(lat1, lng1, lat2, lng2):
    """Calcule la distance en km entre deux points"""
    R = 6371
    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)
    a = sin(dlat/2)**2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlng/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    return R * c


def load_quartiers():
    """Charge tous les quartiers du Cameroun depuis le fichier JSON avec cache"""
    cache_key = 'quartiers_data'
    quartiers = cache.get(cache_key)
    
    if quartiers is not None:
        return quartiers
    
    quartiers_path = os.path.join(settings.BASE_DIR, 'data', 'quartiers_cameroun_detailed.json')
    if not os.path.exists(quartiers_path):
        return []
    
    try:
        with open(quartiers_path, 'r', encoding='utf-8') as f:
            quartiers = json.load(f)
            cache.set(cache_key, quartiers, CACHE_TIMEOUT)
            return quartiers
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def load_quartiers_by_region(region_name):
    """Charge les quartiers d'une région spécifique"""
    quartiers = load_quartiers()
    return [q for q in quartiers if q.get('region', '').lower() == region_name.lower()]


def find_nearest_quartier(lat, lng, quartiers=None):
    """Trouve le quartier le plus proche"""
    if quartiers is None:
        quartiers = load_quartiers()
    if not quartiers:
        return None
    
    best = None
    min_dist = float('inf')
    
    for q in quartiers:
        d = distance_haversine(lat, lng, q.get('lat', 0), q.get('lng', 0))
        if d < min_dist:
            min_dist = d
            best = q
    
    return best


def load_construction_zones():
    """Charge les zones à risque pour la construction avec cache"""
    cache_key = 'construction_zones'
    zones = cache.get(cache_key)
    
    if zones is not None:
        return zones
    
    zones_path = os.path.join(settings.BASE_DIR, 'data', 'zones_risques.json')
    if not os.path.exists(zones_path):
        return []
    
    try:
        with open(zones_path, 'r', encoding='utf-8') as f:
            zones = json.load(f)
            cache.set(cache_key, zones, CACHE_TIMEOUT)
            return zones
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def get_weather_data(lat, lng):
    """Récupère les données météo avec cache (5 minutes)"""
    cache_key = f'weather_{round(lat, 2)}_{round(lng, 2)}'
    weather = cache.get(cache_key)
    
    if weather is not None:
        return weather
    
    pluie_mm = 0.0
    vent_kmh = 0.0
    temperature = 0.0
    humidity = 0.0
    city = "Cameroun"
    
    if settings.OPENWEATHER_API_KEY:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?lat={lat}&lon={lng}"
            f"&appid={settings.OPENWEATHER_API_KEY}"
            f"&units=metric"
        )
        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            # Pluie
            rain = data.get('rain', {})
            pluie_mm = rain.get('1h', rain.get('3h', 0.0))
            
            # Vent (m/s → km/h)
            wind = data.get('wind', {})
            vent_ms = wind.get('speed', 0)
            vent_kmh = vent_ms * 3.6
            
            # Température
            temp = data.get('main', {})
            temperature = temp.get('temp', 0)
            humidity = temp.get('humidity', 0)
            
            city = data.get('name', 'Cameroun')
            
        except requests.exceptions.RequestException:
            pass
    
    weather = {
        'pluie_mm': pluie_mm,
        'vent_kmh': vent_kmh,
        'temperature': temperature,
        'humidity': humidity,
        'city': city
    }
    
    cache.set(cache_key, weather, 300)  # Cache 5 minutes
    return weather


def get_risk_level(score):
    """Convertit un score en niveau de risque"""
    if score >= 80:
        return {'level': 'critique', 'label': '⚠️ Critique', 'color': 'danger', 'badge': 'bg-danger'}
    elif score >= 60:
        return {'level': 'eleve', 'label': '🔴 Élevé', 'color': 'danger', 'badge': 'bg-danger'}
    elif score >= 40:
        return {'level': 'modere', 'label': '🟡 Modéré', 'color': 'warning', 'badge': 'bg-warning'}
    elif score >= 20:
        return {'level': 'faible', 'label': '🟢 Faible', 'color': 'success', 'badge': 'bg-success'}
    else:
        return {'level': 'tres_faible', 'label': '✅ Très faible', 'color': 'info', 'badge': 'bg-info'}


def get_quartier_risk(quartier):
    """Retourne le niveau de risque d'un quartier"""
    zone_risque = quartier.get('zone_risque', 'inconnu')
    mapping = {
        'tres_eleve': {'level': 'tres_eleve', 'label': '🔴 Très élevé', 'color': 'danger', 'score': 85},
        'eleve': {'level': 'eleve', 'label': '🟠 Élevé', 'color': 'warning', 'score': 65},
        'modere': {'level': 'modere', 'label': '🟡 Modéré', 'color': 'warning', 'score': 45},
        'faible': {'level': 'faible', 'label': '🟢 Faible', 'color': 'success', 'score': 25},
        'tres_faible': {'level': 'tres_faible', 'label': '✅ Très faible', 'color': 'info', 'score': 10}
    }
    return mapping.get(zone_risque, {'level': 'inconnu', 'label': '❓ Inconnu', 'color': 'secondary', 'score': 0})


def get_chatbot_response(message):
    """Réponse instantanée du chatbot - VERSION ULTRA-SIMPLIFIÉE"""
    message_lower = message.lower()
    
    # === INONDATIONS ===
    if any(w in message_lower for w in ['inondation', 'inondations', 'eau', 'pluie', 'crue', 'déluge', 'inonde']):
        return "🌊 Les inondations sont fréquentes à Douala, Yaoundé et les zones basses du Cameroun. Les quartiers les plus touchés sont Bépanda, Bonabéri et Logbessou. Pour vous protéger : montez en hauteur et préparez un kit d'urgence."
    
    # === ÉBOULEMENTS ===
    if any(w in message_lower for w in ['éboulement', 'eboulement', 'glissement', 'pente', 'montagne', 'instable']):
        return "🏔️ Les éboulements sont fréquents dans les régions montagneuses : Ouest (Bafoussam), Nord-Ouest (Bamenda) et Sud-Ouest (Buéa). Évitez de construire sur des pentes >8°. Signes : fissures dans le sol, bruits sourds."
    
    # === TEMPÊTES ===
    if any(w in message_lower for w in ['tempête', 'tempete', 'vent', 'orage', 'rafale', 'ouragan']):
        return "🌪️ Les tempêtes sont fréquentes dans les régions côtières (Littoral, Sud-Ouest). Protégez-vous en rentrant les objets volants et en restant à l'intérieur. Des vents >60 km/h sont dangereux."
    
    # === CONSTRUCTION ===
    if any(w in message_lower for w in ['construction', 'bâtir', 'construire', 'terrain', 'bâtiment', 'urbanisme']):
        return "🏗️ Avant de construire, vérifiez les risques naturels : évitez les zones inondables (Douala) et les pentes instables (Bafoussam). Consultez les services d'urbanisme et faites réaliser une étude de sol."
    
    # === ALERTES ===
    if any(w in message_lower for w in ['alerte', 'urgent', 'danger', 'secours', 'urgence', 'pompiers']):
        return "🚨 Numéros d'urgence au Cameroun : SAMU (15), Pompiers (18), Police (17). En cas d'alerte, suivez les consignes officielles, préparez votre kit d'urgence et évacuez si nécessaire."
    
    # === QUARTIERS SPÉCIFIQUES ===
    if 'bépanda' in message_lower or 'bepanda' in message_lower:
        return "📍 Bépanda (Douala) : risque TRÈS ÉLEVÉ d'inondation. Construction fortement déconseillée. Zone à évacuer en cas de fortes pluies."
    
    if 'bonabéri' in message_lower or 'bonaberi' in message_lower:
        return "📍 Bonabéri (Douala) : risque TRÈS ÉLEVÉ d'inondation. Zone proche du fleuve Wouri. Construction déconseillée."
    
    if 'bafoussam' in message_lower:
        return "📍 Bafoussam (Ouest) : risque TRÈS ÉLEVÉ d'éboulement. Zone montagneuse, pentes raides. Construction sur pente nécessite des études approfondies."
    
    if 'bamenda' in message_lower:
        return "📍 Bamenda (Nord-Ouest) : risque ÉLEVÉ d'éboulement. Zone montagneuse."
    
    if 'buéa' in message_lower or 'buea' in message_lower:
        return "📍 Buéa (Sud-Ouest) : risque ÉLEVÉ d'éboulement et de tempêtes. Zone côtière et montagneuse."
    
    if 'douala' in message_lower:
        return "📍 Douala (Littoral) : risque ÉLEVÉ d'inondation, surtout dans les quartiers bas comme Bépanda, Bonabéri et Logbessou. Surveillez les alertes en saison des pluies."
    
    if 'yaoundé' in message_lower or 'yaounde' in message_lower:
        return "📍 Yaoundé (Centre) : risque MODÉRÉ d'inondation et d'éboulement. Certains quartiers bas comme Messa sont exposés."
    
    if 'garoua' in message_lower:
        return "📍 Garoua (Nord) : risque MODÉRÉ d'inondation. Zone proche du fleuve Bénoué."
    
    if 'maroua' in message_lower:
        return "📍 Maroua (Extrême-Nord) : risque MODÉRÉ d'inondation soudaine."
    
    if 'limbe' in message_lower:
        return "📍 Limbe (Sud-Ouest) : risque ÉLEVÉ de tempêtes et MODÉRÉ d'éboulement. Zone côtière."
    
    if 'kribi' in message_lower:
        return "📍 Kribi (Sud) : risque ÉLEVÉ de tempêtes et d'inondation. Zone côtière."
    
    # === RÉGIONS ===
    if 'littoral' in message_lower:
        return "🌊 Région du Littoral : risque ÉLEVÉ d'inondation à Douala, Edéa. Risque MODÉRÉ de tempêtes. Les quartiers Bépanda, Bonabéri sont les plus touchés."
    
    if 'ouest' in message_lower:
        return "🏔️ Région de l'Ouest : risque TRÈS ÉLEVÉ d'éboulement à Bafoussam, Dschang. Zone montagneuse, pentes raides."
    
    if 'nord-ouest' in message_lower or 'nordouest' in message_lower:
        return "🏔️ Région du Nord-Ouest : risque ÉLEVÉ d'éboulement à Bamenda, Bali. Zone montagneuse."
    
    if 'sud-ouest' in message_lower or 'sudouest' in message_lower:
        return "🌪️ Région du Sud-Ouest : risque ÉLEVÉ de tempêtes et d'éboulements à Buéa, Limbe. Zone côtière et montagneuse."
    
    # === SALUTATIONS ===
    if any(w in message_lower for w in ['bonjour', 'salut', 'coucou', 'hello', 'hey']):
        return "👋 Bonjour ! Je suis l'assistant de la plateforme Alerte Catastrophes Cameroun. Posez-moi une question sur les risques naturels (inondations, éboulements, tempêtes) ou sur un quartier spécifique !"
    
    # === MÉTÉO ===
    if any(w in message_lower for w in ['météo', 'meteo', 'climat', 'pluviométrie']):
        return "🌤️ Les données météo utilisées par la plateforme viennent de l'API OpenWeatherMap, en temps réel. Les précipitations sont mesurées en mm/h. Au-delà de 40mm/h, le risque d'inondation augmente."
    
    # === PRÉVENTION ===
    if any(w in message_lower for w in ['prévention', 'prevention', 'protéger', 'protection']):
        return "🛡️ Pour vous protéger des catastrophes : préparez un kit d'urgence (eau, nourriture, lampe), connaissez les numéros d'urgence, évacuez les zones à risque, suivez les consignes officielles."
    
    # === RÉPONSE PAR DÉFAUT ===
    return "🤖 Je suis votre assistant pour les risques naturels au Cameroun. Posez-moi une question sur les inondations, éboulements, tempêtes ou la construction. Vous pouvez aussi me demander des infos sur un quartier spécifique (Douala, Bépanda, Bafoussam, Yaoundé...)."