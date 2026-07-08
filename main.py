from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
from dotenv import load_dotenv
from groq import Groq
from database import (
    init_db, get_or_create_session, create_new_session,
    set_current_session, list_sessions, save_message,
    get_history, save_favorite, get_favorites, delete_favorite
)

load_dotenv()

app = FastAPI(title="Chatbot Médical Multi-Agents")
app.mount("/static", StaticFiles(directory="static"), name="static")

init_db()

from agents import DiagnosticAgent, PharmacieAgent, UrgencesAgent, SuiviAgent
from agents.base_agent import BaseAgent

AGENT_INSTANCES = {
    "general": BaseAgent(
        name="Agent Général",
        system_prompt="Tu es un agent médical généraliste chargé d'orienter les patients. Tu analyses brièvement leurs symptômes et tu les diriges vers le bon spécialiste. Tu parles français, tu es bienveillant et professionnel. Rappelle toujours que tu es une IA et non un médecin réel."
    ),
    "diagnostic": DiagnosticAgent(),
    "pharmacie":  PharmacieAgent(),
    "urgences":   UrgencesAgent(),
    "suivi":      SuiviAgent()
}

# ── Modèles Pydantic ───────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    agent_id: str
    message: str

class ChatResponse(BaseModel):
    response: str
    agent_name: str
    session_id: str

class FavoriteRequest(BaseModel):
    agent_id: str
    title: str

class SessionSwitchRequest(BaseModel):
    session_id: str

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.get("/agents")
async def get_agents():
    return {
        agent_id: {"name": instance.name}
        for agent_id, instance in AGENT_INSTANCES.items()
    }

@app.get("/health")
async def health():
    return {"status": "ok", "agents": list(AGENT_INSTANCES.keys())}

# ── Chat ───────────────────────────────────────────────────────────────────────

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if request.agent_id not in AGENT_INSTANCES:
        raise HTTPException(status_code=404, detail="Agent non trouvé")

    agent = AGENT_INSTANCES[request.agent_id]

    session_id = get_or_create_session(request.agent_id)
    history = get_history(request.agent_id, session_id)
    reply = agent.process(request.message, history)

    save_message(session_id, request.agent_id, "user", request.message)
    save_message(session_id, request.agent_id, "assistant", reply)

    return ChatResponse(
        response=reply,
        agent_name=agent.name,
        session_id=session_id
    )

# ── Historique ─────────────────────────────────────────────────────────────────

@app.get("/history/{agent_id}")
async def get_agent_history(agent_id: str):
    if agent_id not in AGENT_INSTANCES:
        raise HTTPException(status_code=404, detail="Agent non trouvé")
    session_id = get_or_create_session(agent_id)
    messages = get_history(agent_id, session_id)
    return {"agent_id": agent_id, "session_id": session_id, "messages": messages}

# ── Sessions ───────────────────────────────────────────────────────────────────

@app.get("/sessions/{agent_id}")
async def get_sessions(agent_id: str):
    if agent_id not in AGENT_INSTANCES:
        raise HTTPException(status_code=404, detail="Agent non trouvé")
    sessions = list_sessions(agent_id)
    return {"agent_id": agent_id, "sessions": sessions}

@app.post("/sessions/{agent_id}")
async def new_session(agent_id: str):
    if agent_id not in AGENT_INSTANCES:
        raise HTTPException(status_code=404, detail="Agent non trouvé")
    session_id = create_new_session(agent_id)
    return {"agent_id": agent_id, "session_id": session_id}

@app.put("/sessions/{agent_id}")
async def switch_session(agent_id: str, body: SessionSwitchRequest):
    if agent_id not in AGENT_INSTANCES:
        raise HTTPException(status_code=404, detail="Agent non trouvé")
    ok = set_current_session(agent_id, body.session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session non trouvée")
    messages = get_history(agent_id, body.session_id)
    return {"agent_id": agent_id, "session_id": body.session_id, "messages": messages}

# ── Favoris ────────────────────────────────────────────────────────────────────

@app.get("/favorites")
async def list_favorites():
    return get_favorites()

@app.post("/favorites")
async def create_favorite(body: FavoriteRequest):
    session_id = get_or_create_session(body.agent_id)
    messages = get_history(body.agent_id, session_id)
    if not messages:
        raise HTTPException(status_code=400, detail="Aucun message à sauvegarder")
    fav_id = save_favorite(body.agent_id, body.title, messages)
    return {"id": fav_id, "title": body.title}

@app.delete("/favorites/{fav_id}")
async def remove_favorite(fav_id: int):
    ok = delete_favorite(fav_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Favori non trouvé")
    return {"deleted": True}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=3000)