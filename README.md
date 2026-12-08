# Web AI Assistant · FastAPI, Ollama et DuckDuckGo

Ce prototype enrichit les réponses d’un modèle local avec des résultats de recherche web. Ollama exécute le modèle sur la machine. La recherche et la lecture des pages contactent des services externes.

## Démarrage local

Installer Python et [Ollama](https://ollama.com/), puis démarrer le service Ollama et télécharger le modèle.

```sh
ollama pull llama3.2
python -m venv .venv
```

Activer l’environnement avec `source .venv/bin/activate` sous Linux ou macOS, ou `.\.venv\Scripts\Activate.ps1` dans PowerShell.

```sh
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Ouvrir http://127.0.0.1:8000. Le client Ollama utilise `OLLAMA_URL` (par défaut `http://localhost:11434`) et `OLLAMA_MODEL` (par défaut `llama3.2`). Le client est dans `app/claude_client.py`, qui conserve son nom historique.

## Architecture

1. FastAPI reçoit le message.
2. DuckDuckGo renvoie des résultats que le serveur enrichit à partir des pages trouvées.
3. Le serveur fournit ce contexte au modèle Ollama.
4. La réponse est diffusée au navigateur via Server-Sent Events.

| Méthode | Route | Usage |
| --- | --- | --- |
| GET | `/` | Interface du chat |
| GET | `/health` | État du serveur et modèle configuré |
| POST | `/chat` | Conversation en streaming |
| POST | `/search` | Recherche seule |

La fraîcheur des informations dépend des résultats accessibles à la recherche. Vérifier les sources citées avant de réutiliser une réponse.
