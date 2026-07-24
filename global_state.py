import threading

# Variables globales pour l'automation
automation_thread = None
stop_automation_flag = threading.Event()
stats = {
    "emails_processed": 0,
    "responses_generated": 0,
    "last_activity": "Prêt",
    "last_error": "Aucune"
}