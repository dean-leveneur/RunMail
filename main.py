import os
import threading
from utils import logger, resource_path
from config import ELECHUB_API_KEY
from web_server import app, open_browser

def main():
    # Vérification des configurations requises
    missing_env = not ELECHUB_API_KEY
    missing_files = []
    required_files = [
        "prompts/extraction_prompt.txt",
        "prompts/generation_prompt.txt", 
        "prompts/signature_template.html"
    ]
    for file in required_files:
        if not os.path.exists(resource_path(file)):
            missing_files.append(file)

    if missing_env:
        logger.warning("ELECHUB_API_KEY manquant dans le fichier .env. L'application attendra la configuration via l'interface web.")
    if missing_files:
        logger.warning(f"Fichiers requis manquants: {', '.join(missing_files)}. L'application attendra la configuration via l'interface web.")    
        
    logger.info("Démarrage du serveur Flask...")
    
    # Ouvre le navigateur et démarre le serveur Flask
    threading.Thread(target=open_browser, daemon=True).start()
    app.run(port=5000, use_reloader=False, debug=False)

if __name__ == "__main__":
    main()