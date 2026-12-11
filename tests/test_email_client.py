"""Tests de email_client.EmailClient (IMAP et SMTP moqués, aucun réseau)."""

import email
from email.message import EmailMessage as PyEmailMessage

from email_client import EmailClient


def _fabriquer_client():
    return EmailClient("imap.test.local", 993, "smtp.test.local", 587,
                       "moi@test.local", "secret", '"INBOX.Drafts"')


def _message_brut(expediteur, sujet, corps, html=False):
    msg = PyEmailMessage()
    msg["From"] = expediteur
    msg["To"] = "moi@test.local"
    msg["Subject"] = sujet
    msg["Message-ID"] = "<test-123@test.local>"
    if html:
        msg.set_content(corps)
        msg.add_alternative("<html><body>" + corps + "</body></html>", subtype="html")
    else:
        msg.set_content(corps)
    return msg.as_bytes()


class _FauxIMAP:
    """Faux serveur IMAP : enregistre les appels, renvoie des messages préparés."""

    def __init__(self, messages):
        # messages : dict {id en bytes: contenu brut en bytes}
        self.messages = messages
        self.appels = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, utilisateur, mot_de_passe):
        self.appels.append(("login", utilisateur))
        return "OK", [b"Logged in"]

    def select(self, dossier):
        self.appels.append(("select", dossier))
        return "OK", [b"1"]

    def search(self, charset, critere):
        ids = b" ".join(sorted(self.messages.keys()))
        return "OK", [ids]

    def fetch(self, num, _quoi):
        cle = num if isinstance(num, bytes) else str(num).encode()
        brut = self.messages[cle]
        return "OK", [(cle + b" (RFC822)", brut), b")"]

    def store(self, email_id, commande, drapeau):
        self.appels.append(("store", email_id, commande, drapeau))
        return "OK", []

    def append(self, dossier, drapeaux, date, contenu):
        self.appels.append(("append", dossier, drapeaux, contenu))
        return "OK", [b"Append completed"]


class _FauxSMTP:
    """Faux serveur SMTP : accepte starttls et login sans réseau."""

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def starttls(self):
        return None

    def login(self, utilisateur, mot_de_passe):
        return None


def _patch_imap(monkeypatch, faux_imap):
    """Fait en sorte que imaplib.IMAP4_SSL renvoie le faux serveur."""

    class _FabriqueIMAP:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return faux_imap

        def __exit__(self, *args):
            return False

    monkeypatch.setattr("email_client.imaplib.IMAP4_SSL", _FabriqueIMAP)


def test_fetch_new_emails_recupere_les_non_lus(monkeypatch):
    messages = {
        b"1": _message_brut("alice@test.local", "Demande 1", "Bonjour, je voudrais un devis."),
        b"2": _message_brut("bob@test.local", "Demande 2", "Merci de me rappeler.", html=True),
    }
    faux = _FauxIMAP(messages)
    _patch_imap(monkeypatch, faux)
    client = _fabriquer_client()

    recus = client.fetch_new_emails()

    assert len(recus) == 2
    assert recus[0].id == "1"
    assert recus[0].sender == "alice@test.local"
    assert recus[0].subject == "Demande 1"
    assert "devis" in recus[0].body
    assert recus[1].id == "2"
    assert recus[1].sender == "bob@test.local"
    # Pour un message multipart, le corps HTML est préféré au texte brut
    assert "<html>" in recus[1].body


def test_fetch_new_emails_limite_le_nombre(monkeypatch):
    messages = {
        str(i).encode(): _message_brut("exp@test.local", "Sujet %d" % i, "Corps %d" % i)
        for i in range(1, 6)
    }
    faux = _FauxIMAP(messages)
    _patch_imap(monkeypatch, faux)
    client = _fabriquer_client()

    recus = client.fetch_new_emails(top=2)

    assert [m.id for m in recus] == ["4", "5"]


def test_fetch_new_emails_exclut_booking(monkeypatch):
    messages = {
        b"1": _message_brut("booking@example.com", "Réservation", "Détails de réservation."),
        b"2": _message_brut("Booking@Example.com", "Autre", "Autre réservation."),
        b"3": _message_brut("client@test.local", "Vraie demande", "Bonjour."),
    }
    faux = _FauxIMAP(messages)
    _patch_imap(monkeypatch, faux)
    client = _fabriquer_client()

    recus = client.fetch_new_emails()

    assert [m.id for m in recus] == ["3"]


def test_mark_email_as_read(monkeypatch):
    faux = _FauxIMAP({})
    _patch_imap(monkeypatch, faux)
    client = _fabriquer_client()

    client.mark_email_as_read("7")

    assert ("store", "7", "+FLAGS", "\\Seen") in faux.appels


def test_create_draft_reply(monkeypatch):
    original = _message_brut("client@test.local", "Question tarifs", "Quels sont vos tarifs ?")
    faux = _FauxIMAP({b"9": original})
    _patch_imap(monkeypatch, faux)
    client = _fabriquer_client()

    client.create_draft_reply("9", "<p>Voici nos tarifs.</p>")

    appels_append = [a for a in faux.appels if a[0] == "append"]
    assert len(appels_append) == 1
    _, dossier, drapeaux, contenu = appels_append[0]
    assert dossier == '"INBOX.Drafts"'
    assert drapeaux == "\\Draft"
    brouillon = email.message_from_bytes(contenu)
    assert brouillon["To"] == "client@test.local"
    assert brouillon["Subject"] == "Re: Question tarifs"
    assert brouillon["In-Reply-To"] == "<test-123@test.local>"
    partie = brouillon.get_payload()[0]
    corps = partie.get_payload(decode=True).decode("utf-8")
    assert "<p>Voici nos tarifs.</p>" in corps


def test_test_connection_ok(monkeypatch):
    faux = _FauxIMAP({})
    _patch_imap(monkeypatch, faux)
    monkeypatch.setattr("email_client.smtplib.SMTP", _FauxSMTP)
    client = _fabriquer_client()

    assert client.test_connection() is True


def test_test_connection_echec_imap(monkeypatch):
    faux = _FauxIMAP({})
    _patch_imap(monkeypatch, faux)

    def _login_en_echec(*args, **kwargs):
        raise Exception("mauvais identifiants")

    faux.login = _login_en_echec
    client = _fabriquer_client()

    assert client.test_connection() is False
