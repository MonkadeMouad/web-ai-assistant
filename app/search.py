"""
Module de recherche web — utilise DuckDuckGo (sans clé API requise)
et récupère le contenu des pages via httpx + BeautifulSoup.
"""
import asyncio
import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS
from typing import List, Dict
import os

MAX_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", 5))


def search_web(query: str, max_results: int = MAX_RESULTS) -> List[Dict]:
    """
    Recherche DuckDuckGo et retourne une liste de résultats.
    Chaque résultat contient : title, href, body (snippet).
    """
    results = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
    except Exception as e:
        print(f"[search_web] Erreur: {e}")
    return results


async def fetch_page_content(url: str, timeout: int = 8) -> str:
    """
    Télécharge et extrait le texte principal d'une page web.
    Retourne une chaîne tronquée à 2 000 caractères.
    """
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            # Supprime les balises inutiles
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()

            text = soup.get_text(separator=" ", strip=True)
            # Nettoie les espaces multiples
            text = " ".join(text.split())
            return text[:2000]
    except Exception as e:
        return f"[Impossible de récupérer la page: {e}]"


async def enrich_results(results: List[Dict]) -> List[Dict]:
    """
    Enrichit les résultats de recherche avec le contenu des pages (en parallèle).
    """
    tasks = [fetch_page_content(r["url"]) for r in results]
    contents = await asyncio.gather(*tasks)
    for r, content in zip(results, contents):
        r["content"] = content
    return results


def format_results_for_prompt(results: List[Dict]) -> str:
    """
    Formate les résultats enrichis en texte structuré pour le prompt Claude.
    """
    if not results:
        return "Aucun résultat de recherche trouvé."

    lines = []
    for i, r in enumerate(results, 1):
        lines.append(f"### Source {i}: {r['title']}")
        lines.append(f"URL: {r['url']}")
        lines.append(f"Extrait: {r.get('snippet', '')}")
        if r.get("content"):
            lines.append(f"Contenu: {r['content'][:800]}")
        lines.append("")
    return "\n".join(lines)
