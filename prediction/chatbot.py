import random
import re
from django.core.cache import cache


class DisasterChatbot:
    """Assistant intelligent ultra-rapide"""
    
    def __init__(self):
        pass
    
    def get_response(self, message):
        """Réponse rapide sans calculs lourds"""
        message_lower = message.lower()
        
        # Détection des mots-clés (très rapide)
        if any(word in message_lower for word in ['inondation', 'inondations', 'eau', 'pluie', 'crue']):
            return self._response_inondation()
        
        if any(word in message_lower for word in ['éboulement', 'eboulement', 'glissement', 'pente']):
            return self._response_eboulement()
        
        if any(word in message_lower for word in ['tempête', 'tempete', 'vent', 'orage', 'rafale']):
            return self._response_tempete()
        
        if any(word in message_lower for word in ['construction', 'bâtir', 'construire', 'bâtiment']):
            return self._response_construction()
        
        if any(word in message_lower for word in ['alerte', 'urgent', 'danger', 'secours']):
            return self._response_alerte()
        
        if any(word in message_lower for word in ['bonjour', 'salut', 'coucou', 'hello']):
            return "Bonjour ! Je suis l'assistant de la plateforme Alerte Catastrophes Cameroun. Posez-moi une question sur les inondations, éboulements ou tempêtes."
        
        # Vérifier si la question mentionne un quartier (recherche rapide)
        quartiers = [
            'bépanda', 'bonabéri', 'logbessou', 'yaoundé', 'bafoussam', 
            'bamenda', 'douala', 'garoua', 'maroua', 'buéa', 'limbe'
        ]
        
        for q in quartiers:
            if q in message_lower:
                return self._response_quartier(q)
        
        # Réponse par défaut
        return random.choice([
            "Je suis votre assistant pour les risques naturels au Cameroun.",
            "Posez-moi une question sur les inondations, éboulements ou tempêtes.",
            "Je peux vous aider sur les zones à risque pour la construction.",
            "N'hésitez pas à me poser une question sur un quartier spécifique."
        ])
    
    def _response_inondation(self):
        responses = [
            "🌊 Les inondations sont fréquentes à Douala, Yaoundé et les zones basses.",
            "Pour vous protéger : montez en hauteur, préparez un kit d'urgence.",
            "Quartiers à risque : Bépanda, Bonabéri, Logbessou, Ndogpassi.",
            "Les fortes pluies (>50mm) augmentent considérablement le risque d'inondation."
        ]
        return random.choice(responses)
    
    def _response_eboulement(self):
        responses = [
            "🏔️ Risques d'éboulement élevés à Bafoussam, Bamenda, Buéa.",
            "Évitez de construire sur des pentes instables (>8°).",
            "Signes d'éboulement : fissures dans le sol, bruits sourds.",
            "Les zones montagneuses de l'Ouest et du Nord-Ouest sont les plus exposées."
        ]
        return random.choice(responses)
    
    def _response_tempete(self):
        responses = [
            "🌪️ Tempêtes fréquentes dans les régions côtières (Littoral, Sud-Ouest).",
            "Protégez-vous : rentrez les objets volants, restez à l'intérieur.",
            "Des vents >60 km/h peuvent causer des dégâts importants.",
            "Les quartiers côtiers comme Limbe et Kribi sont les plus exposés."
        ]
        return random.choice(responses)
    
    def _response_construction(self):
        responses = [
            "🏗️ Vérifiez toujours les risques naturels avant de construire.",
            "Évitez les zones inondables et les pentes instables (>5°).",
            "Consultez les services d'urbanisme locaux avant tout projet.",
            "Les zones à éviter : Bépanda (inondation), Bafoussam (éboulement)."
        ]
        return random.choice(responses)
    
    def _response_alerte(self):
        responses = [
            "🚨 En cas d'alerte, suivez les consignes officielles immédiatement.",
            "📞 Numéros d'urgence : SAMU (15), Pompiers (18), Police (17).",
            "Préparez votre kit d'urgence : eau, nourriture, médicaments.",
            "Écoutez la radio locale pour les instructions officielles."
        ]
        return random.choice(responses)
    
    def _response_quartier(self, nom):
        risques = {
            'bépanda': "Le quartier Bépanda a un risque TRÈS ÉLEVÉ d'inondation. Construction déconseillée.",
            'bonabéri': "Le quartier Bonabéri a un risque TRÈS ÉLEVÉ d'inondation. Zone proche du fleuve.",
            'logbessou': "Le quartier Logbessou a un risque ÉLEVÉ d'inondation.",
            'bafoussam': "Le quartier Bafoussam a un risque TRÈS ÉLEVÉ d'éboulement. Zones montagneuses.",
            'bamenda': "Le quartier Bamenda a un risque ÉLEVÉ d'éboulement.",
            'buéa': "Le quartier Buéa a un risque ÉLEVÉ d'éboulement et de tempêtes.",
            'limbe': "Le quartier Limbe a un risque ÉLEVÉ de tempêtes et modéré d'éboulement.",
            'douala': "Douala a un risque ÉLEVÉ d'inondation, surtout dans les quartiers bas.",
            'yaoundé': "Yaoundé a un risque MODÉRÉ d'inondation et d'éboulement."
        }
        
        for key, value in risques.items():
            if key in nom.lower():
                return f"📌 {value}"
        
        return f"Le quartier {nom.capitalize()} est surveillé par notre plateforme. Consultez la carte pour plus de détails."


# Instance globale
chatbot = DisasterChatbot()