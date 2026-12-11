"""Tests de utils (fonctions utilitaires pures, sans réseau)."""

import os
from pathlib import Path

import pytest

from utils import encode_image_to_base64, get_exe_dir, load_text_from_file, resource_path


def test_load_text_from_file_lit_un_fichier_existant(tmp_path, monkeypatch):
    (tmp_path / "notes.txt").write_text("contenu de test", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert load_text_from_file("notes.txt") == "contenu de test"


def test_load_text_from_file_manquant_quitte(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        load_text_from_file("inexistant.txt")


def test_encode_image_to_base64_manquant_renvoie_chaine_vide():
    assert encode_image_to_base64("assets/image-inexistante.png") == ""


def test_get_exe_dir_renvoie_le_repertoire_du_module():
    dossier = get_exe_dir()
    assert isinstance(dossier, Path)
    assert dossier.exists()
    assert (dossier / "utils.py").exists()


def test_resource_path_joint_le_chemin():
    chemin = resource_path("prompts/extraction_prompt.txt")
    assert chemin.endswith(os.path.join("prompts", "extraction_prompt.txt"))
