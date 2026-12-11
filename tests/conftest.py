"""Configuration pytest pour RunMail.

Insère la racine du dépôt dans sys.path et définit des variables
d'environnement factices avant l'import des modules de l'application
(config.py les lit au moment de son import).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("LLM_API_URL", "https://api.llm-provider.com/v1/chat/completions")
os.environ.setdefault("LLM_API_KEY", "cle-factice-pour-les-tests")
os.environ.setdefault("EXTRACTION_MODEL", "modele-extraction-test")
os.environ.setdefault("GENERATION_MODEL", "modele-generation-test")
os.environ.setdefault("IMAP_SERVER", "imap.test.local")
os.environ.setdefault("IMAP_PORT", "993")
os.environ.setdefault("SMTP_SERVER", "smtp.test.local")
os.environ.setdefault("SMTP_PORT", "587")
os.environ.setdefault("EMAIL_ADDRESS", "test@test.local")
os.environ.setdefault("EMAIL_PASSWORD", "mot-de-passe-factice")
os.environ.setdefault("IMAP_DRAFTS_FOLDER", '"INBOX.Drafts"')
