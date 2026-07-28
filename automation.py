import time
from datetime import datetime, timedelta
from utils import logger
from email_client import EmailMessage, EmailClient
from llm_service import call_llm_api
from config import (
    EXTRACTION_SYSTEM_PROMPT, GENERATION_SYSTEM_PROMPT, 
    NO_MATCH_IDENTIFIER, AUTOMATION_INTERVAL_SECONDS, 
    LLM_API_URL, LLM_API_KEY, EXTRACTION_MODEL, GENERATION_MODEL,
    IMAP_SERVER, IMAP_PORT, SMTP_SERVER, SMTP_PORT, EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_DRAFTS_FOLDER
)
from global_state import stats, stop_automation_flag

def _process_single_email(mail: EmailMessage, client: EmailClient):
    """Traite un email unique avec extraction, génération et création de brouillon"""
    logger.info(f"Traitement de l'email de '{mail.sender}' - Sujet: '{mail.subject}'")
    stats['last_activity'] = f"Analyse de l'email de {mail.sender}"

    try:
        # Étape 1: Extraction d'informations
        extracted_str = call_llm_api(
            EXTRACTION_SYSTEM_PROMPT, mail.body, EXTRACTION_MODEL, 
            LLM_API_URL, LLM_API_KEY, stats,
            temperature=0.0, mime_type="application/json"
        )
        if not extracted_str:
            logger.warning(f"L'extraction a échoué pour l'email {mail.id}. Marquage comme lu.")
            client.mark_email_as_read(mail.id)
            return

        # Étape 2: Génération de réponse
        response_html = call_llm_api(
            GENERATION_SYSTEM_PROMPT, extracted_str, GENERATION_MODEL,
            LLM_API_URL, LLM_API_KEY, stats,
            temperature=0.2
        )
        if not response_html:
            logger.warning(f"La génération a échoué pour l'email {mail.id}. Marquage comme lu.")
            client.mark_email_as_read(mail.id)
            return

        # Étape 3: Finalisation et création du brouillon
        final_body = response_html
        if NO_MATCH_IDENTIFIER in response_html:
            logger.info(f"Aucun modèle trouvé. Envoi d'une réponse par défaut pour {mail.id}.")
            final_body = "<p>Bonjour,</p><p>Votre demande a bien été reçue et est en cours de traitement.</p>"

        client.create_draft_reply(mail.id, final_body)
        stats['emails_processed'] += 1
        stats['responses_generated'] += 1

        # Marque l'email comme lu après traitement
        client.mark_email_as_read(mail.id)
        
    except Exception as e:
        logger.error(f"Erreur lors du traitement de l'email {mail.id}: {e}")
        stats['last_error'] = f"Erreur traitement email: {e}"
        try:
            client.mark_email_as_read(mail.id)
        except Exception as err:
            logger.warning(f"Impossible de marquer l'email {mail.id} comme lu: {err}")

def automation_worker():
    """Fonction principale du thread d'automatisation"""
    email_client = EmailClient(IMAP_SERVER, IMAP_PORT, SMTP_SERVER, SMTP_PORT, EMAIL_ADDRESS, EMAIL_PASSWORD, IMAP_DRAFTS_FOLDER)
    
    while not stop_automation_flag.is_set():
        logger.info("Début du cycle d'automatisation...")
        stats['last_activity'] = "Recherche de nouveaux e-mails..."
        try:
            if not email_client.test_connection():
                stats['last_error'] = "Connexion IMAP/SMTP impossible"
                stats['last_activity'] = "Erreur de connexion - vérifiez l'authentification"
                stop_automation_flag.wait(AUTOMATION_INTERVAL_SECONDS)
                continue
                
            new_emails = email_client.fetch_new_emails(top=3)
            if not new_emails:
                stats['last_activity'] = f"Aucun nouvel email. Prochain cycle à {datetime.now() + timedelta(seconds=AUTOMATION_INTERVAL_SECONDS):%H:%M:%S}"
            else:
                logger.info(f"{len(new_emails)} nouvel(s) email(s) trouvé(s).")
                for mail in new_emails:
                    if stop_automation_flag.is_set():
                        break
                    _process_single_email(mail, email_client)
                    time.sleep(2)
        except Exception as e:
            stats['last_error'] = f"Erreur cycle: {e}"
            logger.critical(f"Erreur critique dans le worker: {e}", exc_info=True)
        stop_automation_flag.wait(AUTOMATION_INTERVAL_SECONDS)
    
    logger.info("Worker d'automatisation arrêté.")