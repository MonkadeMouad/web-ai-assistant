"""
Client Ollama — remplace Anthropic Claude par un modèle local.
Aucune clé API requise. Ollama doit tourner sur http://localhost:11434
"""
import os
import httpx
import json
from typing import List, Dict, AsyncGenerator

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")

SYSTEM_PROMPT = """Tu es un assistant IA expert doté d'une capacité de recherche web en temps réel.

Ton rôle :
- Répondre aux questions de l'utilisateur avec précision et clarté.
- Lorsque des résultats de recherche web te sont fournis, les analyser et les synthétiser.
- Citer tes sources en mentionnant les URLs pertinentes.
- Si une information est incertaine ou non trouvée, le dire clairement.
- Répondre en français par défaut, sauf si l'utilisateur choisit une autre langue.
- Structurer tes réponses avec des titres, listes ou tableaux quand c'est pertinent.

Format des sources : quand tu utilises une source web, mentionne-la ainsi → [Source: titre](url)
"""


def build_messages(
    history: List[Dict],
    user_message: str,
    search_context: str = "",
) -> List[Dict]:
    """Construit la liste de messages pour Ollama."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += list(history)

    if search_context:
        content = (
            f"**Question:** {user_message}\n\n"
            f"**Résultats de recherche web:**\n\n{search_context}\n\n"
            f"Analyse ces résultats et réponds de manière complète et sourcée."
        )
    else:
        content = user_message

    messages.append({"role": "user", "content": content})
    return messages


async def stream_response(
    history: List[Dict],
    user_message: str,
    search_context: str = "",
) -> AsyncGenerator[str, None]:
    """
    Envoie la conversation à Ollama et stream la réponse token par token.
    """
    messages = build_messages(history, user_message, search_context)

    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream(
            "POST",
            f"{OLLAMA_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": True,
            },
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line:
                    try:
                        data = json.loads(line)
                        token = data.get("message", {}).get("content", "")
                        if token:
                            yield token
                        if data.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue


def get_response(
    history: List[Dict],
    user_message: str,
    search_context: str = "",
) -> str:
    """Version synchrone — utilisée pour les tests."""
    import asyncio

    async def collect():
        result = ""
        async for token in stream_response(history, user_message, search_context):
            result += token
        return result

    return asyncio.run(collect())
