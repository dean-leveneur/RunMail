import os
import sys
import threading
import webbrowser
import time
from pathlib import Path
from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from dotenv import dotenv_values

from utils import get_exe_dir, logger, resource_path
from config import (
    ENV_FIELDS, ELECHUB_API_KEY, IMAP_SERVER, SMTP_SERVER, 
    EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_PORT, SMTP_PORT, IMAP_DRAFTS_FOLDER
)
from email_client import EmailClient
from global_state import automation_thread, stop_automation_flag, stats

app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)

# Création d'un client email global pour les tests
email_client_global = EmailClient(IMAP_SERVER, IMAP_PORT, SMTP_SERVER, SMTP_PORT, EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_DRAFTS_FOLDER)

def open_browser():
    """Ouvre le navigateur après le démarrage du serveur"""
    time.sleep(1)
    webbrowser.open_new("http://127.0.0.1:5000")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/auth/status", methods=['GET'])
def auth_status():
    try:
        is_authenticated = email_client_global.test_connection()
        return jsonify({"authenticated": is_authenticated})
    except Exception as e:
        logger.error(f"Erreur dans /api/auth/status: {e}")
        return jsonify({"authenticated": False, "error": str(e)}), 500

@app.route("/api/automation/start", methods=['POST'])
def automation_start():
    global automation_thread
    
    # Import ici pour éviter les importations circulaires
    from automation import automation_worker
    
    essentials = ["ELECHUB_API_KEY", "IMAP_SERVER", "SMTP_SERVER", "EMAIL_ADDRESS", "EMAIL_PASSWORD"]
    missing_vars = [v for v in essentials if not os.getenv(v)]
    if missing_vars:
        return jsonify({
            "success": False,
            "message": f"Configuration incomplète. Variables manquantes : {', '.join(missing_vars)}"
        }), 400
    if not email_client_global.test_connection():
        return jsonify({
            "success": False, 
            "message": "Veuillez vérifier la connexion IMAP/SMTP avant de démarrer l'automatisation."
        }), 401
    if automation_thread and automation_thread.is_alive():
        return jsonify({
            "success": False, 
            "message": "L'automatisation est déjà en cours."
        })
    stop_automation_flag.clear()
    automation_thread = threading.Thread(target=automation_worker, daemon=True)
    automation_thread.start()
    logger.info("Automatisation démarrée")
    return jsonify({"success": True, "message": "Automatisation démarrée."})

@app.route("/api/automation/stop", methods=['POST'])
def automation_stop():
    global automation_thread
    stop_automation_flag.set()
    if automation_thread:
        automation_thread.join(timeout=5)
    logger.info("Automatisation arrêtée")
    return jsonify({"success": True, "message": "Automatisation arrêtée."})

@app.route("/shutdown", methods=['POST'])
def shutdown():
    stop_automation_flag.set()
    logger.info("Arrêt du serveur demandé via /shutdown")
    def shutdown_server():
        time.sleep(0.5)
        os._exit(0)
    threading.Thread(target=shutdown_server, daemon=True).start()
    return "Serveur en cours d'arrêt..."

@app.route("/api/stats", methods=['GET'])
def api_stats():
    is_running = automation_thread and automation_thread.is_alive()
    return jsonify({**stats, "is_running": is_running})

@app.route("/api/test-connection", methods=['GET'])
def test_connection():
    try:
        if email_client_global.test_connection():
            return jsonify({
                "success": True, 
                "message": "Connexion IMAP/SMTP réussie."
            })
        else:
            return jsonify({
                "success": False, 
                "message": "La connexion a échoué. Vérifiez les identifiants."
            })
    except Exception as e:
        logger.error(f"Erreur inattendue dans /api/test-connection: {e}", exc_info=True)
        return jsonify({
            "success": False, 
            "message": f"Erreur inattendue: {e}"
        }), 500

@app.route("/api/settings/env", methods=["GET", "POST"])
def api_settings_env():
    env_path = get_exe_dir() / ".env"
    if request.method == "GET":
        if not os.path.exists(env_path):
            return jsonify({"content": ""})
        with open(env_path, "r", encoding="utf-8") as f:
            return jsonify({"content": f.read()})
    else:
        data = request.json
        content = data.get("content", "")
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(content)
        return jsonify({"success": True})

@app.route("/api/settings/prompt/<prompt_name>", methods=["GET", "POST"])
def api_settings_prompt(prompt_name):
    allowed = {
        "extraction": "prompts/extraction_prompt.txt",
        "generation": "prompts/generation_prompt.txt",
        "signature": "prompts/signature_template.html"
    }
    if prompt_name not in allowed:
        return jsonify({"error": "Prompt inconnu"}), 404
    file_path = resource_path(allowed[prompt_name])
    if request.method == "GET":
        if not os.path.exists(file_path):
            return jsonify({"content": ""})
        with open(file_path, "r", encoding="utf-8") as f:
            return jsonify({"content": f.read()})
    else:
        data = request.json
        content = data.get("content", "")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return jsonify({"success": True})

@app.route("/api/settings/status", methods=["GET"])
def api_settings_status():
    env_path = get_exe_dir() / ".env"
    env_exists = os.path.exists(env_path)
    env_content = ""
    if env_exists:
        with open(env_path, "r", encoding="utf-8") as f:
            env_content = f.read()
    # Vérifie la présence des variables essentielles
    essentials = ["ELECHUB_API_KEY", "IMAP_SERVER", "SMTP_SERVER", "EMAIL_ADDRESS", "EMAIL_PASSWORD"]
    missing_vars = [v for v in essentials if not os.getenv(v)]
    # Vérifie les prompts
    prompts = {
        "extraction": os.path.exists(resource_path("prompts/extraction_prompt.txt")),
        "generation": os.path.exists(resource_path("prompts/generation_prompt.txt")),
        "signature": os.path.exists(resource_path("prompts/signature_template.html")),
    }
    return jsonify({
        "env_exists": env_exists,
        "env_content": env_content,
        "missing_vars": missing_vars,
        "prompts": prompts
    })

@app.route("/api/settings/env-fields", methods=["GET", "POST"])
def api_settings_env_fields():
    env_path = get_exe_dir() / ".env"
    if request.method == "GET":
        values = dotenv_values(str(env_path)) if os.path.exists(env_path) else {}
        # Remplir les valeurs manquantes par défaut
        data = []
        for key, label in ENV_FIELDS:
            data.append({
                "key": key,
                "label": label,
                "value": values.get(key, "")
            })
        return jsonify(data)
    else:
        data = request.json  # [{key, value}, ...]
        lines = []
        for field in data:
            key = field.get("key")
            value = field.get("value", "")
            if key:
                lines.append(f'{key}={value}')
        with open(env_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        return jsonify({"success": True})