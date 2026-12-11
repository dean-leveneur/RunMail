# RunMail : assistant de réponse aux e-mails (IA)

> Outil interne développé pendant mon stage chez RunHélico (La Réunion) : il lit les e-mails entrants, propose une réponse rédigée par IA et l'enregistre en brouillon. Utilisé en conditions réelles pendant le stage, environ 50 e-mails par jour.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=flat-square&logo=flask&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI_API-412991?style=flat-square&logo=openai&logoColor=white)
![IMAP/SMTP](https://img.shields.io/badge/IMAP_SMTP-EA4335?style=flat-square&logo=gmail&logoColor=white)

## Le besoin

En stage, les réponses e-mail prenaient du temps : chaque demande client demandait de relire le contexte, de rédiger une réponse adaptée, puis de l'envoyer. J'ai proposé puis développé un assistant qui automatise la partie répétitive, en laissant à l'humain le contrôle final.

## Ce que fait l'outil

- **Lecture de la boîte e-mail** via IMAP (messages entrants, pièces jointes, contexte).
- **Génération d'une proposition de réponse** via l'API OpenAI, avec des prompts personnalisables (extraction des informations, génération, modèle de signature).
- **Enregistrement en brouillon ou envoi** via SMTP, selon le choix de l'utilisateur.
- **Interface web de contrôle** (Flask) : relire les brouillons proposés, les modifier, les envoyer.

![Interface RunMail](assets/runmail-interface.png)

## Démo

Interface web avec une configuration de démonstration : tableau de bord, panneau de paramètres (identifiants, modèles, prompts) et test de connexion. La boucle d'automatisation (lecture des e-mails, génération de brouillons par IA) nécessite une vraie boîte mail et une clé API, elle n'est pas montrée ici.

![Démo RunMail](assets/runmail-demo.gif)

## Architecture

```
main.py               # Point d'entrée : vérifie la config, lance le serveur Flask (port 5000)
├── web_server.py     # Serveur Flask + interface web
├── email_client.py   # Connexion e-mail (IMAP / SMTP)
├── llm_service.py    # Appels à l'API OpenAI
├── automation.py     # Traitement automatique des messages entrants
├── config.py         # Configuration (variables d'environnement, .env)
├── utils.py          # Fonctions utilitaires
├── prompts/          # extraction_prompt.txt, generation_prompt.txt, signature_template.html
├── templates/        # Interface web (HTML)
└── static/           # Interface web (CSS, JS)
```

## Installation

```bash
pip install -r requirements.txt
```

Créer un fichier `.env` avec la clé API et les identifiants e-mail (voir `config.py`), puis :

```bash
python main.py
```

L'interface s'ouvre dans le navigateur sur `http://localhost:5000`.

## Tests

Tests unitaires pytest dans `tests/` : appels LLM moqués, IMAP/SMTP moqués, traitement automatique des e-mails, routes Flask avec le client de test. Aucun appel réseau réel, aucune vraie clé API.

```bash
pip install -r requirements-test.txt
python -m pytest
```

Les tests sont aussi lancés automatiquement à chaque push (GitHub Actions, `.github/workflows/ci.yml`).

## Stack

Python 3 · Flask 3.1 · API OpenAI · IMAP / SMTP · python-dotenv

## Contexte

Projet réalisé en autonomie pendant mon stage ouvrier chez RunHélico (juin-juillet 2025, La Réunion) : besoin repéré sur place, outil proposé, développé et utilisé en conditions réelles par l'équipe.
