"""M9 — API FastAPI : `POST /ask` (question en français → réponse + requête SQL).

Lancer : uvicorn src.api.main:app --reload
"""
from __future__ import annotations

import json

from fastapi import FastAPI
from pydantic import BaseModel

from src.agent.agent import ask

app = FastAPI(title="Élites Voyages — Agent décisionnel", version="0.1.0")


class Question(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def poser_question(payload: Question) -> dict:
    reponse = ask(payload.question)
    # lignes rendues sûres pour JSON (Decimal / numpy -> chaîne si besoin)
    lignes = json.loads(json.dumps(reponse.lignes, default=str)) if reponse.lignes else None
    return {
        "question": reponse.question,
        "reponse": reponse.reponse,
        "sql": reponse.sql,          # affichée pour vérification (transparence)
        "refus": reponse.refus,
        "tentatives": reponse.tentatives,
        "lignes": lignes,
    }
