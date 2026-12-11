"""Tests de llm_service.call_llm_api (API LLM moquée, aucun appel réseau)."""

import json
from unittest.mock import MagicMock, patch

import requests

from llm_service import call_llm_api


def _reponse_ok(contenu="Bonjour, voici une réponse."):
    reponse = MagicMock()
    reponse.json.return_value = {
        "choices": [{"message": {"content": contenu}}]
    }
    reponse.raise_for_status.return_value = None
    return reponse


def test_appel_reussi_renvoie_le_contenu():
    stats = {}
    with patch("llm_service.requests.post", return_value=_reponse_ok("Réponse test")) as post_moque:
        resultat = call_llm_api("prompt système", "contenu utilisateur", "modele-test",
                                "https://api.test/v1/chat", "cle-test", stats)
    assert resultat == "Réponse test"
    assert stats == {}
    _, kwargs = post_moque.call_args
    assert kwargs["headers"]["Authorization"] == "Bearer cle-test"
    assert kwargs["json"]["model"] == "modele-test"
    assert kwargs["json"]["messages"] == [
        {"role": "system", "content": "prompt système"},
        {"role": "user", "content": "contenu utilisateur"},
    ]
    assert kwargs["json"]["temperature"] == 0.2
    assert kwargs["json"]["top_p"] == 0.95


def test_parametres_optionnels_transmis():
    stats = {}
    with patch("llm_service.requests.post", return_value=_reponse_ok()) as post_moque:
        call_llm_api("s", "u", "m", "https://api.test", "k", stats,
                     temperature=0.7, top_p=0.5, max_tokens=100,
                     mime_type="application/json")
    payload = post_moque.call_args[1]["json"]
    assert payload["temperature"] == 0.7
    assert payload["top_p"] == 0.5
    assert payload["max_output_tokens"] == 100
    assert payload["response_mime_type"] == "application/json"


def test_reponse_non_json_renvoie_chaine_vide():
    stats = {}
    reponse = MagicMock()
    reponse.raise_for_status.return_value = None
    reponse.json.side_effect = json.JSONDecodeError("pas du JSON", "doc", 0)
    reponse.text = "ceci n'est pas du JSON"
    with patch("llm_service.requests.post", return_value=reponse):
        assert call_llm_api("s", "u", "m", "https://api.test", "k", stats) == ""
    assert stats["last_error"] == "Réponse API LLM invalide (non-JSON)"


def test_erreur_http_renvoie_chaine_vide():
    stats = {}
    reponse = MagicMock()
    reponse.raise_for_status.side_effect = requests.HTTPError("500 Erreur serveur")
    with patch("llm_service.requests.post", return_value=reponse):
        assert call_llm_api("s", "u", "m", "https://api.test", "k", stats) == ""
    assert "Erreur API LLM" in stats["last_error"]


def test_reponse_sans_choices_renvoie_chaine_vide():
    stats = {}
    reponse = MagicMock()
    reponse.json.return_value = {"autre": "chose"}
    reponse.raise_for_status.return_value = None
    with patch("llm_service.requests.post", return_value=reponse):
        assert call_llm_api("s", "u", "m", "https://api.test", "k", stats) == ""
    assert stats["last_error"] == "Réponse API LLM invalide"


def test_exception_reseau_renvoie_chaine_vide():
    stats = {}
    with patch("llm_service.requests.post",
               side_effect=requests.ConnectionError("hors ligne")):
        assert call_llm_api("s", "u", "m", "https://api.test", "k", stats) == ""
    assert "Erreur API LLM" in stats["last_error"]
