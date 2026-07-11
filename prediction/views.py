import os
import json
import pickle
import requests
from datetime import datetime
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.core.cache import cache
from django.conf import settings
from .forms import RisqueForm
from .models import AlertHistory, DisasterPrediction, ConstructionRisk
from .utils import *


# ----- VUES PRINCIPALES -----

def index(request):
    """Page d'accueil"""
    return render(request, 'prediction/index.html', {
        'user_authenticated': request.user.is_authenticated,
    })


@login_required
def dashboard(request):
    """Tableau de bord avec carte interactive"""
    form = RisqueForm()
    resultat = None
    quartier_risque = None
    
    # ⚡ Récupération rapide de l'historique (5 dernières analyses)
    historique = DisasterPrediction.objects.filter(user=request.user).order_by('-created_at')[:5]
    
    lat = request.GET.get('lat')
    lng = request.GET.get('lng')
    
    if lat and lng:
        lat = float(lat)
        lng = float(lng)
        
        if not is_in_cameroon(lat, lng):
            messages.warning(request, "⚠️ Zone non couverte. Service disponible sur tout le Cameroun.")
            resultat = {'error': 'Zone non couverte'}
        else:
            # ⚡ Vérifier le cache (5 minutes)
            cache_key = f'pred_{round(lat,2)}_{round(lng,2)}'
            quartier_risque = cache.get(cache_key)
            
            if quartier_risque is None:
                quartier = find_nearest_quartier(lat, lng)
                
                if quartier:
                    nom_quartier = quartier.get('nom', 'Inconnu')
                    region = quartier.get('region', 'Inconnue')
                    
                    # Météo (avec cache intégré)
                    weather = get_weather_data(lat, lng)
                    pluie_mm = weather['pluie_mm']
                    vent_kmh = weather['vent_kmh']
                    
                    pente = quartier.get('pente_deg', 2.0)
                    dist_riviere = quartier.get('dist_riviere_m', 500)
                    altitude = quartier.get('altitude', 100)
                    type_sol = quartier.get('type_sol', 'argileux')
                    
                    # Prédictions
                    predictions = predict_all_risks(pluie_mm, pente, vent_kmh, altitude, type_sol, dist_riviere)
                    
                    quartier_risque = {
                        'quartier': nom_quartier,
                        'region': region,
                        'pluie_mm': round(pluie_mm, 1),
                        'vent_kmh': round(vent_kmh, 1),
                        'pente_deg': round(pente, 1),
                        'inondation': predictions['inondation'],
                        'eboulement': predictions['eboulement'],
                        'tempete': predictions['tempete'],
                        'global': predictions['global'],
                        'lat': lat,
                        'lng': lng,
                        'zone_risque': quartier.get('zone_risque', 'inconnu')
                    }
                    
                    # Mettre en cache (5 minutes)
                    cache.set(cache_key, quartier_risque, 300)
                    
                    # Enregistrement en base
                    try:
                        DisasterPrediction.objects.create(
                            user=request.user,
                            quartier=nom_quartier,
                            region=region,
                            lat=lat,
                            lng=lng,
                            inondation_score=predictions['inondation'],
                            eboulement_score=predictions['eboulement'],
                            tempete_score=predictions['tempete'],
                            global_score=predictions['global'],
                            pluie_mm=round(pluie_mm, 1),
                            pente_deg=round(pente, 1),
                            vent_kmh=round(vent_kmh, 1)
                        )
                    except:
                        pass
                    
                    # Alerte si risque élevé
                    if predictions['global'] > 60:
                        send_alert_email(
                            request.user,
                            nom_quartier,
                            region,
                            predictions['global'],
                            predictions['inondation'],
                            predictions['eboulement'],
                            predictions['tempete'],
                            lat, lng
                        )
                        messages.warning(request, f"🚨 ALERTE ! Risque élevé à {nom_quartier} ({predictions['global']}%)")
    
    context = {
        'form': form,
        'resultat': resultat,
        'quartier_risque': quartier_risque,
        'historique': historique,
        'user_authenticated': request.user.is_authenticated,
    }
    return render(request, 'prediction/dashboard.html', context)


@login_required
def api_prediction(request):
    """API de prédiction pour la carte - AVEC CACHE"""
    if request.method == 'GET':
        try:
            lat = float(request.GET.get('lat'))
            lng = float(request.GET.get('lng'))
        except (TypeError, ValueError):
            return JsonResponse({'error': 'Coordonnées invalides'}, status=400)
        
        if not is_in_cameroon(lat, lng):
            return JsonResponse({
                'error': 'Zone non couverte. Service disponible sur tout le Cameroun.'
            }, status=400)
        
        # ⚡ Vérifier le cache (5 minutes)
        cache_key = f'api_{round(lat,2)}_{round(lng,2)}'
        cached_response = cache.get(cache_key)
        
        if cached_response is not None:
            return JsonResponse(cached_response)
        
        # Météo
        weather = get_weather_data(lat, lng)
        pluie_mm = weather['pluie_mm']
        vent_kmh = weather['vent_kmh']
        city = weather['city']
        
        # Quartier le plus proche
        quartiers = load_quartiers()
        quartier = find_nearest_quartier(lat, lng, quartiers)
        
        if quartier:
            nom_quartier = quartier.get('nom', 'Cameroun')
            region = quartier.get('region', 'Inconnue')
            pente = quartier.get('pente_deg', 2.0)
            dist_riviere = quartier.get('dist_riviere_m', 500)
            altitude = quartier.get('altitude', 100)
            type_sol = quartier.get('type_sol', 'argileux')
            zone_risque = quartier.get('zone_risque', 'inconnu')
        else:
            nom_quartier = 'Cameroun'
            region = 'Inconnue'
            pente = 2.0
            dist_riviere = 500
            altitude = 100
            type_sol = 'argileux'
            zone_risque = 'inconnu'
        
        # Prédictions
        predictions = predict_all_risks(pluie_mm, pente, vent_kmh, altitude, type_sol, dist_riviere)
        
        response_data = {
            'quartier': nom_quartier,
            'region': region,
            'zone_risque': zone_risque,
            'pluie_mm': round(pluie_mm, 1),
            'vent_kmh': round(vent_kmh, 1),
            'pente_deg': round(pente, 1),
            'inondation': predictions['inondation'],
            'eboulement': predictions['eboulement'],
            'tempete': predictions['tempete'],
            'global': predictions['global'],
            'city': city,
            'in_cameroon': True
        }
        
        # Mettre en cache
        cache.set(cache_key, response_data, 300)
        
        # Enregistrer en base
        if request.user.is_authenticated:
            try:
                DisasterPrediction.objects.create(
                    user=request.user,
                    quartier=nom_quartier,
                    region=region,
                    lat=lat,
                    lng=lng,
                    inondation_score=predictions['inondation'],
                    eboulement_score=predictions['eboulement'],
                    tempete_score=predictions['tempete'],
                    global_score=predictions['global'],
                    pluie_mm=round(pluie_mm, 1),
                    pente_deg=round(pente, 1),
                    vent_kmh=round(vent_kmh, 1)
                )
                
                if predictions['global'] > 60:
                    send_alert_email(
                        request.user,
                        nom_quartier,
                        region,
                        predictions['global'],
                        predictions['inondation'],
                        predictions['eboulement'],
                        predictions['tempete'],
                        lat, lng
                    )
            except:
                pass
        
        return JsonResponse(response_data)


@login_required
def search_location(request):
    """Recherche un quartier par nom"""
    query = request.GET.get('q', '')
    if not query or len(query) < 2:
        return JsonResponse({'results': []})
    
    # Cache pour la recherche
    cache_key = f'search_{query.lower()}'
    results = cache.get(cache_key)
    
    if results is not None:
        return JsonResponse({'results': results})
    
    quartiers = load_quartiers()
    results = []
    query_lower = query.lower()
    
    for q in quartiers:
        nom = q.get('nom', '').lower()
        if query_lower in nom:
            results.append({
                'nom': q.get('nom', ''),
                'region': q.get('region', ''),
                'lat': q.get('lat', 0),
                'lng': q.get('lng', 0),
                'zone_risque': q.get('zone_risque', 'inconnu')
            })
            if len(results) >= 10:
                break
    
    cache.set(cache_key, results, 600)
    return JsonResponse({'results': results[:10]})


@login_required
def historique_view(request):
    """Page d'historique des analyses"""
    alerts = DisasterPrediction.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'prediction/historique.html', {'alerts': alerts})


@login_required
def chatbot_view(request):
    """Page de l'assistant intelligent"""
    return render(request, 'prediction/chatbot.html')


@login_required
def chatbot_api(request):
    """API du chatbot - CORRIGÉE"""
    import json
    
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)
    
    try:
        data = json.loads(request.body)
        message = data.get('message', '').strip()
        
        if not message:
            return JsonResponse({'response': "Veuillez poser une question."})
        
        # Réponse instantanée
        response = get_chatbot_response(message)
        return JsonResponse({'response': response})
        
    except json.JSONDecodeError:
        return JsonResponse({'response': "Je n'ai pas compris. Pouvez-vous reformuler ?"})
    except Exception as e:
        print(f"Erreur chatbot: {e}")
        return JsonResponse({'response': "Désolé, une erreur est survenue. Réessayez."})


@login_required
def construction_view(request):
    """Page des zones à risque pour la construction"""
    zones = load_construction_zones()
    return render(request, 'prediction/construction.html', {'zones': zones})


@login_required
def conseils(request):
    """Page des vidéos de sensibilisation"""
    return render(request, 'prediction/conseils.html')


@login_required
def test_alerte(request):
    """Test des alertes"""
    quartier = "Bépanda"
    region = "Littoral"
    global_score = 87.5
    inondation = 92.0
    eboulement = 45.0
    tempete = 65.0
    lat = 4.0519
    lng = 9.7357
    
    try:
        DisasterPrediction.objects.create(
            user=request.user,
            quartier=quartier,
            region=region,
            lat=lat,
            lng=lng,
            inondation_score=inondation,
            eboulement_score=eboulement,
            tempete_score=tempete,
            global_score=global_score,
            pluie_mm=120.0,
            pente_deg=1.2,
            vent_kmh=55.0
        )
        
        email_sent = send_alert_email(
            request.user,
            quartier,
            region,
            global_score,
            inondation,
            eboulement,
            tempete,
            lat, lng
        )
        
        if email_sent:
            messages.success(request, f"✅ Email envoyé à {request.user.email} !")
            messages.warning(request, f"🚨 ALERTE SIMULÉE : {global_score}% à {quartier}")
        else:
            messages.error(request, "❌ Échec de l'envoi. Vérifie ta configuration email.")
    except Exception as e:
        messages.error(request, f"❌ Erreur : {str(e)}")
    
    return redirect('prediction:dashboard')


# ----- FONCTIONS UTILITAIRES -----

def predict_all_risks(pluie_mm, pente_deg, vent_kmh, altitude=100, type_sol='argileux', dist_riviere=500):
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
    results['inondation'] = round(inondation_score, 1)
    results['eboulement'] = round(eboulement_score, 1)
    results['tempete'] = round(tempete_score, 1)
    results['global'] = round(
        (inondation_score * 0.4 + eboulement_score * 0.35 + tempete_score * 0.25),
        1
    )
    
    return results


def send_alert_email(user, quartier, region, global_score, inondation, eboulement, tempete, lat, lng):
    """Envoie un email d'alerte"""
    if not user or not user.email:
        return False
    
    subject = f"🚨 ALERTE - {quartier} - {global_score}%"
    
    message = f"""
Bonjour {user.username},

⚠️ ALERTE MULTI-RISQUES DÉTECTÉE

- Quartier : {quartier}
- Région : {region}
- Score global : {global_score}%

🌊 Inondation : {inondation}%
🏔️ Éboulement : {eboulement}%
🌪️ Tempête : {tempete}%

📌 Recommandations :
1. Suivez les consignes officielles
2. Préparez votre kit d'urgence
3. Évitez les zones à risque

🗺️ Consultez la carte : http://127.0.0.1:8000/dashboard/

Restez en sécurité,
L'équipe Alerte Catastrophes Cameroun
"""
    
    try:
        send_mail(
            subject,
            message,
            settings.EMAIL_HOST_USER,
            [user.email],
            fail_silently=False,
        )
        return True
    except Exception as e:
        print(f"Erreur email : {e}")
        return False