# 🤖 Web AI Assistant — Python + FastAPI + Claude

Assistant IA avec recherche web en temps réel, propulsé par **Claude (Anthropic)** et **DuckDuckGo**.

## 📁 Structure du projet

```
web-ai-assistant/
├── app/
│   ├── __init__.py          # Package Python
│   ├── main.py              # Application FastAPI (routes, SSE streaming)
│   ├── claude_client.py     # Client Anthropic Claude (streaming)
│   └── search.py            # Module recherche web (DuckDuckGo + scraping)
├── static/
│   ├── css/style.css        # Interface utilisateur (dark terminal aesthetic)
│   └── js/app.js            # Frontend JS (SSE, markdown, état UI)
├── templates/
│   └── index.html           # Template Jinja2 (interface principale)
├── .env.example             # Variables d'environnement à copier
├── requirements.txt         # Dépendances Python
├── run.py                   # Point d'entrée Uvicorn
└── README.md                # Ce fichier
```

## 🚀 Installation & Démarrage

### 1. Cloner / télécharger le projet
```bash
cd web-ai-assistant
```

### 2. Créer un environnement virtuel
```bash
python -m venv venv
source venv/bin/activate        # Linux/Mac
# ou : venv\Scripts\activate   # Windows
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Configurer les variables d'environnement
```bash
cp .env.example .env
# Éditez .env et ajoutez votre clé ANTHROPIC_API_KEY
```

### 5. Lancer le serveur
```bash
python run.py
# ou directement : uvicorn app.main:app --reload
```

### 6. Ouvrir dans le navigateur
```
http://localhost:8000
```

## ⚙️ Variables d'environnement (.env)

| Variable            | Défaut                         | Description                    |
|---------------------|--------------------------------|--------------------------------|
| `ANTHROPIC_API_KEY` | *(obligatoire)*                | Clé API Anthropic              |
| `CLAUDE_MODEL`      | `claude-sonnet-4-20250514`    | Modèle Claude à utiliser       |
| `MAX_SEARCH_RESULTS`| `5`                            | Nb de résultats web            |
| `MAX_TOKENS`        | `2048`                         | Tokens max en réponse          |
| `PORT`              | `8000`                         | Port du serveur                |
| `DEBUG`             | `true`                         | Rechargement automatique       |

## 🔌 API Endpoints

| Méthode | Route      | Description                              |
|---------|------------|------------------------------------------|
| `GET`   | `/`        | Interface utilisateur HTML               |
| `GET`   | `/health`  | Statut du serveur + config              |
| `POST`  | `/chat`    | Conversation (streaming SSE)            |
| `POST`  | `/search`  | Recherche web seule (debug)             |

## 🏗️ Architecture & Pipeline

```
Utilisateur → FastAPI /chat
    │
    ├─ 1. Recherche DuckDuckGo (query → résultats)
    ├─ 2. Enrichissement (fetch + scraping des pages)
    ├─ 3. Formatage du contexte pour Claude
    └─ 4. Streaming Claude → SSE → Navigateur
```

## 📦 Dépendances principales

- **FastAPI** — Framework web async
- **Anthropic** — SDK officiel Claude
- **DuckDuckGo Search** — Recherche sans clé API
- **BeautifulSoup4** — Scraping HTML
- **httpx** — Client HTTP async
- **Uvicorn** — Serveur ASGI
