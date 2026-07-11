from django.urls import path
from . import views

app_name = 'prediction'

urlpatterns = [
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/prediction/', views.api_prediction, name='api_prediction'),
    path('search/', views.search_location, name='search_location'),
    path('historique/', views.historique_view, name='historique'),
    path('chatbot/', views.chatbot_view, name='chatbot'),
    path('chatbot/api/', views.chatbot_api, name='chatbot_api'),  # ✅ Vérifie cette ligne
    path('construction/', views.construction_view, name='construction'),
    path('conseils/', views.conseils, name='conseils'),
    path('test-alerte/', views.test_alerte, name='test_alerte'),
]