# RunMail

Assistant IA de réponse aux e-mails — projet de stage chez **Run Hélicoptères** (La Réunion).

![Interface de RunMail Automatisation](assets/runmail-interface.png)

## À quoi ça sert ?

RunMail se connecte à une boîte mail IMAP, lit les nouveaux messages, génère une réponse via API LLM (OpenAI / compatible), et enregistre un brouillon prêt à être envoyé. Le tout depuis une interface web Flask.

- ~50 e-mails traités par jour
- Automatisation IMAP/SMTP complète
- Interface web accessible en local (http://127.0.0.1:5000)
- Brouillons HTML avec signature personnalisée
- Déploiement sur serveur local (Windows, Linux)

## Stack

- **Python** (Flask, imaplib, smtplib)
- **API** — OpenAI / LLM compatible (LLM Provider)
- **Front** — HTML/CSS/JS (interface web embarquée)
- **Auth** — connexion directe IMAP/SMTP (mot de passe d'application)

## Installation rapide

```bash
git clone https://github.com/dean-leveneur/runmail.git
cd runmail
pip install -r requirements.txt
python main.py
```

Le `.env` est généré automatiquement au premier lancement. Remplissez vos identifiants email et votre clé API depuis l'interface Paramètres.

## Contexte

Développé dans le cadre d'un stage à La Réunion pour automatiser la gestion des e-mails entrants. Objectif : gagner du temps sur le tri et la rédaction de réponses quotidiennes.

---

Projet perso — Dean
