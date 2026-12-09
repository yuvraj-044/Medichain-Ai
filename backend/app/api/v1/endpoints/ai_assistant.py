"""
AI Decision Assistant API Endpoints

Provides grounded Q&A over live supply chain telemetry using configured LLM
(OpenAI, Anthropic, or Gemini) with deterministic rule-based fallback.
"""

from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.assistant.service import AssistantService
from app.api.v1.deps import get_current_user, get_db
from app.core.config import settings
from app.models.user import User

router = APIRouter()


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    hospital_id: Optional[UUID] = None
    medicine_id: Optional[UUID] = None
    force_fallback: bool = False


class SummaryRequest(BaseModel):
    hospital_id: Optional[UUID] = None
    medicine_id: Optional[UUID] = None


def _resolve_provider() -> tuple[str, dict]:
    pref = (settings.LLM_PROVIDER or "auto").lower()
    if pref == "groq" and settings.GROQ_API_KEY:
        return "groq", {"api_key": settings.GROQ_API_KEY, "llm_model": settings.GROQ_MODEL}
    if pref == "openai" and settings.OPENAI_API_KEY:
        return "openai", {"api_key": settings.OPENAI_API_KEY}
    if pref == "anthropic" and settings.ANTHROPIC_API_KEY:
        return "anthropic", {"api_key": settings.ANTHROPIC_API_KEY}
    if pref == "gemini" and settings.GEMINI_API_KEY:
        return "gemini", {"api_key": settings.GEMINI_API_KEY}
    if pref == "auto":
        if settings.GROQ_API_KEY:
            return "groq", {"api_key": settings.GROQ_API_KEY, "llm_model": settings.GROQ_MODEL}
        if settings.OPENAI_API_KEY:
            return "openai", {"api_key": settings.OPENAI_API_KEY}
        if settings.ANTHROPIC_API_KEY:
            return "anthropic", {"api_key": settings.ANTHROPIC_API_KEY}
        if settings.GEMINI_API_KEY:
            return "gemini", {"api_key": settings.GEMINI_API_KEY}
    return "rule_based", {}


@router.get("/status")
async def assistant_status(current_user: User = Depends(get_current_user)):
    provider, kwargs = _resolve_provider()
    return {
        "active_provider": provider,
        "active_model": kwargs.get("llm_model") if provider == "groq" else None,
        "llm_configured": provider != "rule_based",
        "fallback_ready": True,
    }


@router.post("/ask")
async def ask_assistant(
    payload: AskRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    provider, kwargs = _resolve_provider()
    service = AssistantService(db=db, llm_provider=provider, **kwargs)
    resp = await service.ask(
        query=payload.question,
        hospital_id=payload.hospital_id,
        medicine_id=payload.medicine_id,
        force_fallback=payload.force_fallback,
    )
    suggestions = await service.get_suggested_questions(payload.hospital_id, payload.medicine_id)
    data = resp.to_dict()
    data["question"] = payload.question
    data["suggestions"] = suggestions[:4]
    return data


@router.get("/suggestions")
async def get_assistant_suggestions(
    hospital_id: Optional[UUID] = None,
    medicine_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    provider, kwargs = _resolve_provider()
    service = AssistantService(db=db, llm_provider=provider, **kwargs)
    suggestions = await service.get_suggested_questions(hospital_id, medicine_id)
    return {"data": suggestions}


@router.post("/shortage-summary")
async def shortage_summary(
    payload: SummaryRequest = SummaryRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AssistantService(db=db)
    answer = await service.get_shortage_summary(payload.hospital_id)
    return {"answer": answer, "sources": ["Stockout risk assessments"], "method": "rule_based"}


@router.post("/expiry-summary")
async def expiry_summary(
    payload: SummaryRequest = SummaryRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AssistantService(db=db)
    answer = await service.get_expiry_summary(payload.hospital_id)
    return {"answer": answer, "sources": ["Expiry risk analysis"], "method": "rule_based"}


@router.post("/transfer-recommendations")
async def transfer_recommendations_summary(
    payload: SummaryRequest = SummaryRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AssistantService(db=db)
    answer = await service.get_transfer_recommendations(payload.medicine_id)
    return {"answer": answer, "sources": ["Redistribution engine"], "method": "rule_based"}


@router.post("/procurement-recommendations")
async def procurement_recommendations_summary(
    payload: SummaryRequest = SummaryRequest(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AssistantService(db=db)
    answer = await service.get_procurement_recommendations(payload.hospital_id, payload.medicine_id)
    return {"answer": answer, "sources": ["Procurement engine"], "method": "rule_based"}
