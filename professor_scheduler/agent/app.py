from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .query_handler import answer_question
from .neo4j_connection import get_driver, close_driver

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="Professor Schedule Assistant", version="1.0.0")

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)

@app.get("/")
def home():
    return FileResponse(ROOT / "agent" / "templates" / "index.html")

@app.get("/api/health")
def health():
    try:
        get_driver().verify_connectivity()
        return {"status": "ok", "neo4j": "connected"}
    except Exception as exc:
        return {"status": "error", "neo4j": str(exc)}

@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        return answer_question(request.message.strip())
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))

@app.on_event("shutdown")
def shutdown_event():
    close_driver()
