"""
Point d'entrée FastAPI — Assistant IA avec recherche web.

Routes :
  GET  /          → Interface HTML
  POST /chat      → Endpoint principal (streaming SSE)
  POST /search    → Recherche web seule (debug)
  GET  /health    → Health check
"""
import os
import json
import asyncio
from contextlib import asynccontextmanager
from typing import List, Dict

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from app.search import search_web, enrich_results, format_results_for_prompt
from app.claude_client import stream_response

# ── Pydantic models ────────────────────────────────────────────────────────────

class Message(BaseModel):
    role: str   # "user" | "assistant"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[Message] = []
    use_web_search: bool = True

class SearchRequest(BaseModel):
    query: str
    max_results: int = 5

# ── App setup ──────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Web AI Assistant",
    description="Assistant IA avec recherche web en temps réel — powered by Claude & DuckDuckGo",
    version="1.0.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Sert l'interface utilisateur principale."""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    """Health check — vérifie que la clé API est configurée."""
    return {
        "status": "ok",
        "model": os.getenv("OLLAMA_MODEL", "llama3.2"),
        "ollama_url": os.getenv("OLLAMA_URL", "http://localhost:11434"),
    }


@app.post("/search")
async def web_search_endpoint(req: SearchRequest):
    """Lance une recherche web et retourne les résultats enrichis (debug/test)."""
    results = search_web(req.query, req.max_results)
    enriched = await enrich_results(results)
    return {"query": req.query, "results": enriched}


@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    """
    Endpoint principal — pipeline complet :
      1. Recherche web (si activée)
      2. Enrichissement des résultats
      3. Streaming de la réponse Claude via SSE
    """
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")

    # Convertit l'historique Pydantic en dicts
    history = [{"role": m.role, "content": m.content} for m in req.history]

    async def event_stream():
        search_context = ""
        search_results_meta = []

        # ── Étape 1 : Recherche web ────────────────────────────────────────────
        if req.use_web_search:
            yield f"data: {json.dumps({'type': 'status', 'text': '🔍 Recherche web en cours…'})}\n\n"
            await asyncio.sleep(0)  # flush

            loop = asyncio.get_event_loop()
            results = await loop.run_in_executor(
                None, search_web, req.message
            )

            if results:
                yield f"data: {json.dumps({'type': 'status', 'text': f'📄 {len(results)} sources trouvées. Lecture…'})}\n\n"
                await asyncio.sleep(0)

                # ── Étape 2 : Enrichissement ───────────────────────────────────
                enriched = await enrich_results(results)
                search_context = format_results_for_prompt(enriched)
                search_results_meta = [
                    {"title": r["title"], "url": r["url"]} for r in enriched
                ]

                yield f"data: {json.dumps({'type': 'sources', 'sources': search_results_meta})}\n\n"
            else:
                yield f"data: {json.dumps({'type': 'status', 'text': 'ℹ️ Pas de résultats web. Réponse depuis la base de connaissances…'})}\n\n"

        # ── Étape 3 : Streaming Claude ─────────────────────────────────────────
        yield f"data: {json.dumps({'type': 'status', 'text': '🤖 Génération de la réponse…'})}\n\n"

        full_response = ""
        async for token in stream_response(history, req.message, search_context):
            full_response += token
            yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'full_response': full_response})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
