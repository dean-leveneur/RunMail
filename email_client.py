import imaplib
import smtplib
import email
import time
from email.header import decode_header, make_header
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dataclasses import dataclass
from utils import logger
from config import SIGNATURE_HTML

@dataclass
class EmailMessage:
    id: str
    sender: str
    subject: str
    body: str

class EmailClient:
    """Client pour IMAP/SMTP avec gestion des brouillons"""
    def __init__(self, imap_server, imap_port, smtp_server, smtp_port, email_address, email_password, drafts_folder):
        self.imap_server = imap_server
        self.imap_port = imap_port
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email_address = email_address
        self.email_password = email_password
        self.drafts_folder = drafts_folder

    def fetch_new_emails(self, top=3):
        """Récupère les N derniers emails non lus depuis la boîte de réception"""
        mails = []
        with imaplib.IMAP4_SSL(self.imap_server, self.imap_port) as imap:
            imap.login(self.email_address, self.email_password)
            imap.select("INBOX")
            status, messages = imap.search(None, '(UNSEEN)')
            mail_ids = messages[0].split()
            for num in mail_ids[-top:]:
                status, msg_data = imap.fetch(num, '(RFC822)')
                for response_part in msg_data:
                    if isinstance(response_part, tuple):
                        msg = email.message_from_bytes(response_part[1])
                        subject = str(make_header(decode_header(msg["Subject"])))
                        sender = email.utils.parseaddr(msg.get("From"))[1]

                        # Exclusion de l'expéditeur spécifique
                        if sender.lower() == "booking@example.com":
                            continue

                        body = ""
                        if msg.is_multipart():
                            for part in msg.walk():
                                ctype = part.get_content_type()
                                if ctype == "text/html":
                                    body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
                                    break
                                elif ctype == "text/plain" and not body:
                                    body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
                        else:
                            body = msg.get_payload(decode=True).decode(msg.get_content_charset() or "utf-8", errors="ignore")
                        mails.append(EmailMessage(id=num.decode(), sender=sender, subject=subject, body=body))
            imap.logout()
        return mails

    def mark_email_as_read(self, email_id):
        """Marque un email comme lu (flag \\\\Seen) dans la boîte de réception"""
        with imaplib.IMAP4_SSL(self.imap_server, self.imap_port) as imap:
            imap.login(self.email_address, self.email_password)
            imap.select("INBOX")
            imap.store(email_id, '+FLAGS', '\\Seen')
            imap.logout()

    def create_draft_reply(self, original_email_id, html_body):
        """Crée un brouillon de réponse dans le dossier Drafts à partir d'un email original"""
        # Récupère l'email original pour le reply-to
        with imaplib.IMAP4_SSL(self.imap_server, self.imap_port) as imap:
            imap.login(self.email_address, self.email_password)
            imap.select("INBOX")
            status, msg_data = imap.fetch(original_email_id, '(RFC822)')
            msg = email.message_from_bytes(msg_data[0][1])
            to_addr = email.utils.parseaddr(msg.get("From"))[1]
            subject = "Re: " + str(make_header(decode_header(msg["Subject"])))
            in_reply_to = msg.get("Message-ID")
            imap.logout()

        # Prépare le message
        reply = MIMEMultipart("alternative")
        reply["From"] = self.email_address
        reply["To"] = to_addr
        reply["Subject"] = subject
        if in_reply_to:
            reply["In-Reply-To"] = in_reply_to
            reply["References"] = in_reply_to
        reply.attach(MIMEText(html_body + SIGNATURE_HTML, "html"))

        # Ajoute dans le dossier Drafts
        with imaplib.IMAP4_SSL(self.imap_server, self.imap_port) as imap:
            imap.login(self.email_address, self.email_password)
            # Sélectionne le dossier Drafts (attention au nom exact)
            status, _ = imap.select(self.drafts_folder)
            if status != "OK":
                # Essaye d'autres noms si besoin
                status, _ = imap.select('"Drafts"')
                if status != "OK":
                    status, _ = imap.select('"Brouillons"')
                    if status != "OK":
                        raise Exception("Impossible de sélectionner le dossier Drafts")
            flags = '\\Draft'
            date = imaplib.Time2Internaldate(time.time())
            imap.append(self.drafts_folder, flags, date, reply.as_bytes())
            imap.logout()

    def test_connection(self):
        """Teste la connexion IMAP (et SMTP) avec les identifiants configurés"""
        try:
            with imaplib.IMAP4_SSL(self.imap_server, self.imap_port) as imap:
                imap.login(self.email_address, self.email_password)
                imap.logout()
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as smtp:
                smtp.starttls()
                smtp.login(self.email_address, self.email_password)
            return True
        except Exception as e:
            logger.error(f"Erreur de connexion IMAP/SMTP: {e}")
            return False