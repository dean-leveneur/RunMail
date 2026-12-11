"""Tests de automation._process_single_email (LLM et client moqués)."""

import pytest

from automation import _process_single_email
from email_client import EmailMessage
from global_state import stats


class _FauxClient:
    """Faux client e-mail : enregistre brouillons et marquages comme lus."""

    def __init__(self):
        self.brouillons = []
        self.lus = []

    def mark_email_as_read(self, email_id):
        self.lus.append(email_id)

    def create_draft_reply(self, email_id, corps):
        self.brouillons.append((email_id, corps))


@pytest.fixture(autouse=True)
def _reinitialiser_stats():
    stats["emails_processed"] = 0
    stats["responses_generated"] = 0
    stats["last_activity"] = "Prêt"
    stats["last_error"] = "Aucune"
    yield
    stats["emails_processed"] = 0
    stats["responses_generated"] = 0
    stats["last_activity"] = "Prêt"
    stats["last_error"] = "Aucune"


def _fabriquer_email():
    return EmailMessage(id="42", sender="client@test.local",
                        subject="Question", body="Bonjour, quels sont vos tarifs ?")


def test_traitement_complet_cree_un_brouillon(monkeypatch):
    reponses_llm = iter(['{"sujet": "tarifs"}', "<p>Voici nos tarifs.</p>"])
    monkeypatch.setattr("automation.call_llm_api",
                        lambda *args, **kwargs: next(reponses_llm))
    client = _FauxClient()

    _process_single_email(_fabriquer_email(), client)

    assert client.brouillons == [("42", "<p>Voici nos tarifs.</p>")]
    assert client.lus == ["42"]
    assert stats["emails_processed"] == 1
    assert stats["responses_generated"] == 1


def test_aucun_modele_trouve_utilise_la_reponse_par_defaut(monkeypatch):
    reponses_llm = iter(['{"sujet": "autre"}',
                         "Désolé [[AUCUN_MODELE_TROUVE]] pour cette demande."])
    monkeypatch.setattr("automation.call_llm_api",
                        lambda *args, **kwargs: next(reponses_llm))
    client = _FauxClient()

    _process_single_email(_fabriquer_email(), client)

    assert len(client.brouillons) == 1
    assert client.brouillons[0][1] == (
        "<p>Bonjour,</p>"
        "<p>Votre demande a bien été reçue et est en cours de traitement.</p>"
    )
    assert client.lus == ["42"]


def test_extraction_en_echec_marque_comme_lu_sans_brouillon(monkeypatch):
    monkeypatch.setattr("automation.call_llm_api", lambda *args, **kwargs: "")
    client = _FauxClient()

    _process_single_email(_fabriquer_email(), client)

    assert client.brouillons == []
    assert client.lus == ["42"]
    assert stats["emails_processed"] == 0


def test_generation_en_echec_marque_comme_lu_sans_brouillon(monkeypatch):
    reponses_llm = iter(['{"sujet": "tarifs"}', ""])
    monkeypatch.setattr("automation.call_llm_api",
                        lambda *args, **kwargs: next(reponses_llm))
    client = _FauxClient()

    _process_single_email(_fabriquer_email(), client)

    assert client.brouillons == []
    assert client.lus == ["42"]
    assert stats["emails_processed"] == 0


def test_exception_dans_le_traitement_marque_comme_lu(monkeypatch):
    def _llm_en_echec(*args, **kwargs):
        raise RuntimeError("API indisponible")

    monkeypatch.setattr("automation.call_llm_api", _llm_en_echec)
    client = _FauxClient()

    _process_single_email(_fabriquer_email(), client)

    assert client.brouillons == []
    assert client.lus == ["42"]
    assert "Erreur traitement email" in stats["last_error"]
