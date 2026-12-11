"""Tests des routes Flask de web_server (client de test, client e-mail moqué)."""

from unittest.mock import MagicMock

import pytest

import web_server
from web_server import app


@pytest.fixture()
def client():
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def client_email_moque(monkeypatch):
    faux = MagicMock()
    faux.test_connection.return_value = True
    monkeypatch.setattr(web_server, "email_client_global", faux)
    return faux


def test_index_renvoie_200(client):
    reponse = client.get("/")
    assert reponse.status_code == 200


def test_stats(client):
    reponse = client.get("/api/stats")
    assert reponse.status_code == 200
    donnees = reponse.get_json()
    assert "emails_processed" in donnees
    assert "responses_generated" in donnees
    assert "last_activity" in donnees
    assert "last_error" in donnees
    # L'automation n'a jamais démarré : automation_thread vaut None, donc
    # l'endpoint renvoie null pour is_running (falsy, pas False).
    assert not donnees["is_running"]


def test_test_connection_ok(client, client_email_moque):
    reponse = client.get("/api/test-connection")
    assert reponse.status_code == 200
    assert reponse.get_json() == {
        "success": True,
        "message": "Connexion IMAP/SMTP réussie.",
    }


def test_test_connection_echec(client, client_email_moque):
    client_email_moque.test_connection.return_value = False
    reponse = client.get("/api/test-connection")
    assert reponse.status_code == 200
    assert reponse.get_json()["success"] is False


def test_automation_start_sans_config(client, monkeypatch):
    for var in ["LLM_API_KEY", "IMAP_SERVER", "SMTP_SERVER",
                "EMAIL_ADDRESS", "EMAIL_PASSWORD"]:
        monkeypatch.delenv(var, raising=False)
    reponse = client.post("/api/automation/start")
    assert reponse.status_code == 400
    assert reponse.get_json()["success"] is False
    assert "Configuration incomplète" in reponse.get_json()["message"]


def test_settings_env_fields(client):
    reponse = client.get("/api/settings/env-fields")
    assert reponse.status_code == 200
    donnees = reponse.get_json()
    assert isinstance(donnees, list)
    cles = [champ["key"] for champ in donnees]
    assert "LLM_API_KEY" in cles
    assert "EMAIL_ADDRESS" in cles
    for champ in donnees:
        assert "key" in champ and "label" in champ and "value" in champ


def test_settings_status(client):
    reponse = client.get("/api/settings/status")
    assert reponse.status_code == 200
    donnees = reponse.get_json()
    assert donnees["prompts"]["extraction"] is True
    assert donnees["prompts"]["generation"] is True
    assert donnees["prompts"]["signature"] is True


def test_settings_prompt_inconnu(client):
    reponse = client.get("/api/settings/prompt/inexistant")
    assert reponse.status_code == 404


def test_settings_prompt_extraction(client):
    reponse = client.get("/api/settings/prompt/extraction")
    assert reponse.status_code == 200
    assert len(reponse.get_json()["content"]) > 0
