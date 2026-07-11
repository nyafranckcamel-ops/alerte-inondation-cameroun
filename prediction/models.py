from django.db import models
from django.contrib.auth.models import User

class AlertHistory(models.Model):
    """Historique des alertes (conservé)"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    quartier = models.CharField(max_length=100)
    lat = models.FloatField()
    lng = models.FloatField()
    pluie_mm = models.FloatField()
    probabilite = models.FloatField()
    risque = models.CharField(max_length=50)
    created_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(default=False)
    
    # NOUVEAU : Type de catastrophe
    disaster_type = models.CharField(max_length=50, default='inondation')
    
    def __str__(self):
        return f"{self.quartier} - {self.disaster_type} - {self.probabilite}%"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Historique d'alerte"
        verbose_name_plural = "Historiques d'alertes"


class DisasterPrediction(models.Model):
    """NOUVEAU : Prédiction multi-risques"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    quartier = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    lat = models.FloatField()
    lng = models.FloatField()
    
    # Scores par type
    inondation_score = models.FloatField(default=0)
    eboulement_score = models.FloatField(default=0)
    tempete_score = models.FloatField(default=0)
    global_score = models.FloatField(default=0)
    
    # Données utilisées
    pluie_mm = models.FloatField(default=0)
    pente_deg = models.FloatField(default=0)
    vent_kmh = models.FloatField(default=0)
    sol_type = models.CharField(max_length=50, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.quartier} - Score global: {self.global_score}%"
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Prédiction multi-risques"
        verbose_name_plural = "Prédictions multi-risques"


class ConstructionRisk(models.Model):
    """NOUVEAU : Zones à risque pour la construction"""
    quartier = models.CharField(max_length=100)
    region = models.CharField(max_length=100)
    lat = models.FloatField()
    lng = models.FloatField()
    
    # Niveaux de risque
    risque_eboulement = models.CharField(max_length=20, choices=[
        ('faible', 'Faible'),
        ('modere', 'Modéré'),
        ('eleve', 'Élevé'),
        ('tres_eleve', 'Très élevé')
    ], default='faible')
    
    risque_inondation = models.CharField(max_length=20, choices=[
        ('faible', 'Faible'),
        ('modere', 'Modéré'),
        ('eleve', 'Élevé'),
        ('tres_eleve', 'Très élevé')
    ], default='faible')
    
    risque_tempete = models.CharField(max_length=20, choices=[
        ('faible', 'Faible'),
        ('modere', 'Modéré'),
        ('eleve', 'Élevé'),
        ('tres_eleve', 'Très élevé')
    ], default='faible')
    
    recommandation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.quartier} - Éboulement: {self.risque_eboulement}"
    
    class Meta:
        verbose_name = "Zone à risque construction"
        verbose_name_plural = "Zones à risque construction"