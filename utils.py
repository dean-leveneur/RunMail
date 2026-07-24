import os
import sys
import logging
import base64
from pathlib import Path

# Configuration du logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def resource_path(relative_path: str) -> str:
    """Résout le chemin des ressources pour les exécutables ou en développement"""
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def get_exe_dir():
    """Obtient le répertoire de l'exécutable ou du script"""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    else:
        return Path(__file__).parent

def load_text_from_file(filepath: str) -> str:
    """Charge le contenu d'un fichier texte"""
    full_path = resource_path(filepath)
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        logger.error(f"Erreur critique : Fichier requis introuvable à '{full_path}'")
        sys.exit(1)

def encode_image_to_base64(image_path: str) -> str:
    """Encode une image en base64 pour l'inclure dans HTML"""
    try:
        with open(resource_path(image_path), 'rb') as image_file:
            return base64.b64encode(image_file.read()).decode('utf-8')
    except FileNotFoundError:
        logger.warning(f"Image pour la signature introuvable : {image_path}")
        return ""