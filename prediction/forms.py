from django import forms

class RisqueForm(forms.Form):
    pluie_mm = forms.FloatField(
        label='Précipitations (mm/24h)',
        min_value=0,
        max_value=200,
        initial=50,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    pente_deg = forms.FloatField(
        label='Pente (degrés)',
        min_value=0,
        max_value=30,
        initial=3,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )
    dist_riviere_m = forms.FloatField(
        label='Distance à la rivière (mètres)',
        min_value=0,
        max_value=2000,
        initial=300,
        widget=forms.NumberInput(attrs={'class': 'form-control'})
    )