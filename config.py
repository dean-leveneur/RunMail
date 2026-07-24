import os
from pathlib import Path
from dotenv import load_dotenv, dotenv_values
from utils import get_exe_dir, logger, load_text_from_file, encode_image_to_base64

# Valeurs par défaut pour le .env
DEFAULT_ENV = """# API ElectronHub
ELECHUB_API_URL=https://api.electronhub.ai/v1/chat/completions
ELECHUB_API_KEY=VOTRE_CLE_API

# Modèles LLM
EXTRACTION_MODEL=gemini-1.5-flash-8b
GENERATION_MODEL=gemini-1.5-flash-8b

# Connexion email
IMAP_SERVER=imap.votre-fournisseur.com
IMAP_PORT=993
SMTP_SERVER=smtp.votre-fournisseur.com
SMTP_PORT=587
EMAIL_ADDRESS=adresse@domaine.com
EMAIL_PASSWORD=motdepasse
IMAP_DRAFTS_FOLDER="INBOX.Drafts"
"""

def ensure_env_exists():
    """Assure que le fichier .env existe, sinon le crée avec des valeurs par défaut"""
    env_path = get_exe_dir() / ".env"
    if not env_path.exists():
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(DEFAULT_ENV)

# Assure que le fichier .env existe
ensure_env_exists()

# Charge les variables d'environnement
env_path = get_exe_dir() / ".env"
load_dotenv(str(env_path))

# Champs de configuration pour l'interface
ENV_FIELDS = [
    ("EMAIL_ADDRESS", "Adresse e-mail"),
    ("EMAIL_PASSWORD", "Mot de passe e-mail"),
    ("IMAP_DRAFTS_FOLDER", "Dossier Brouillons IMAP"),
    ("ELECHUB_API_KEY", "Clé API ElectronHub"),
    ("ELECHUB_API_URL", "URL API ElectronHub"),
    ("EXTRACTION_MODEL", "Modèle Extraction"),
    ("GENERATION_MODEL", "Modèle Génération"),
    ("IMAP_SERVER", "Serveur IMAP"),
    ("IMAP_PORT", "Port IMAP"),
    ("SMTP_SERVER", "Serveur SMTP"),
    ("SMTP_PORT", "Port SMTP"),
]

# --- ElectronHub API Configuration ---
ELECHUB_API_URL = os.getenv("ELECHUB_API_URL", "https://api.electronhub.ai/v1/chat/completions")
ELECHUB_API_KEY = os.getenv("ELECHUB_API_KEY")
EXTRACTION_MODEL = os.getenv("EXTRACTION_MODEL", "gemini-1.5-flash-8b")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gemini-1.5-flash-8b")

# --- IMAP/SMTP Configuration ---
IMAP_SERVER = os.getenv("IMAP_SERVER")
IMAP_PORT = int(os.getenv("IMAP_PORT", "993"))
SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
IMAP_DRAFTS_FOLDER = os.getenv("IMAP_DRAFTS_FOLDER", '"INBOX.Drafts"')

# Intervalles et constantes
AUTOMATION_INTERVAL_SECONDS = 60
NO_MATCH_IDENTIFIER = "[[AUCUN_MODELE_TROUVE]]"

# Chargement des prompts
EXTRACTION_SYSTEM_PROMPT = load_text_from_file("prompts/extraction_prompt.txt")
GENERATION_SYSTEM_PROMPT = load_text_from_file("prompts/generation_prompt.txt")
SIGNATURE_TEMPLATE = load_text_from_file("prompts/signature_template.html")

# Préparation de la signature HTML
SIGNATURE_HTML = SIGNATURE_TEMPLATE.format(
    phone_icon_b64=encode_image_to_base64('assets/phone_icon.png'),
    email_icon_b64=encode_image_to_base64('assets/email_icon.png'),
    web_icon_b64=encode_image_to_base64('assets/web_icon.png'),
    address_icon_b64=encode_image_to_base64('assets/address_icon.png'),
    banner_b64=encode_image_to_base64('assets/banner.png')
)