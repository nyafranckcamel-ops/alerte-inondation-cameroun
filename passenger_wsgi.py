import os
import sys

# Ajouter le chemin du projet
path = os.path.dirname(os.path.abspath(__file__))
if path not in sys.path:
    sys.path.append(path)

# Charger les variables d'environnement
from dotenv import load_dotenv
load_dotenv(os.path.join(path, '.env'))

# Configurer Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alerte_inondation.settings')

# Lancer l'application
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()