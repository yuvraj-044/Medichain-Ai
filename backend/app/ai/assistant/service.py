"""
AI Decision Assistant Service

Main service that coordinates LLM adapters, fallback system,
and backend data retrieval to answer user questions.
"""
import logging
from typing import Dict, Any, List, Optional
from uuid import UUID
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.assistant.adapter import (
    LLMAdapter,
    create_llm_adapter,
    LLMProvider,
    LLMResponse,
    LLMMessage,
)
from app.ai.assistant.fallback import RuleBasedFallback, FallbackContextBuilder
from app.services.forecasting_service import ForecastingService
from app.services.redistribution_service import RedistributionService
from app.services.procurement_service import ProcurementService
from app.services.inventory_service import InventoryService
from app.services.expiry_service import ExpiryService
from app.services.consumption_service import ConsumptionService
from app.core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class AssistantResponse:
    """Structured response from the AI Assistant"""
    answer: str
    sources: List[str]
    confidence: float
    method: str  # "llm" or "rule_based"
    provider: Optional[str] = None
    model: Optional[str] = None
    disclaimer: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer": self.answer,
            "sources": self.sources,
            "confidence": self.confidence,
            "method": self.method,
            "provider": self.provider,
            "model": self.model,
            "disclaimer": self.disclaimer,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class AssistantService:
    """
    AI Decision Assistant Service.

    Answers questions using structured application data.
    - Retrieves factual information from backend services
    - Never invents hospital stock or demand figures
    - Never directly modifies inventory
    - Explains reasoning behind recommendations
    - Uses LLM provider through configurable adapter
    - Provides rule-based fallback if LLM unavailable
    - Never exposes secrets or sensitive records
    """

    SYSTEM_PROMPT = """You are the MediChain AI Decision Assistant, an intelligent system for healthcare medicine supply chain management.

Your role is to answer questions using ONLY the structured data provided in the context. You must:

1. NEVER invent hospital stock levels, demand figures, or any numerical data
2. NEVER make clinical decisions or medical recommendations
3. ALWAYS explain the reasoning behind your answers
4. ONLY use the factual data provided in the CONTEXT
5. If data is not available, clearly state "I don't have that information"
6. Cite the data sources you used (e.g., "Based on current inventory data...", "According to the forecast for Hospital X...")

You can answer questions about:
- Shortage risks and stockout predictions
- Medicine demand forecasts and consumption trends
- Expiry risks and batches approaching expiration
- Potential donors for redistribution
- Transfer proposals and redistribution recommendations
- Procurement recommendations (reorder points, EOQ, urgency, Scenario A vs B)
- Inventory distribution and availability

When the LLM is unavailable, a rule-based fallback provides deterministic answers from the same data."""

    def __init__(
        self,
        db: AsyncSession,
        llm_provider: str = "rule_based",
        llm_model: Optional[str] = None,
        **llm_kwargs
    ):
        self.db = db

        # Initialize backend services
        self.forecasting = ForecastingService(db)
        self.redistribution = RedistributionService(db)
        self.procurement = ProcurementService(db)
        self.inventory = InventoryService(db)
        self.expiry = ExpiryService(db)
        self.consumption = ConsumptionService(db)

        # Initialize LLM adapter
        resolved_model = llm_model or llm_kwargs.pop("model", None)
        self.llm_adapter = create_llm_adapter(
            provider=llm_provider,
            model=resolved_model,
            **llm_kwargs
        )
        self.llm_provider = llm_provider
        self.llm_model = resolved_model or self.llm_adapter.model

        # Initialize fallback system
        self.fallback = RuleBasedFallback()
        self.context_builder = FallbackContextBuilder(
            forecasting_service=self.forecasting,
            redistribution_service=self.redistribution,
            procurement_service=self.procurement,
            inventory_service=self.inventory,
            expiry_service=self.expiry,
            consumption_service=self.consumption,
        )

        # Track if LLM is available
        self._llm_available = None

    async def _check_llm_availability(self) -> bool:
        """Check if LLM provider is available (cached)"""
        if self._llm_available is None:
            if self.llm_provider == "rule_based":
                self._llm_available = True
            else:
                self._llm_available = await self.llm_adapter.is_available()
        return self._llm_available

    async def ask(
        self,
        query: str,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None,
        include_context: bool = True,
        force_fallback: bool = False
    ) -> AssistantResponse:
        """
        Answer a user question using application data.

        Args:
            query: User's natural language question
            hospital_id: Optional hospital filter
            medicine_id: Optional medicine filter
            include_context: Whether to include application data context
            force_fallback: Force use of rule-based fallback

        Returns:
            AssistantResponse with answer and metadata
        """
        # Determine which method to use
        use_llm = not force_fallback and await self._check_llm_availability()
        method = "llm" if use_llm else "rule_based"

        # Build context from backend services
        context = {}
        sources = []

        if include_context:
            context = await self.context_builder.build_full_context(hospital_id, medicine_id)
            sources = self._extract_sources(context, hospital_id, medicine_id)

        # Generate response
        if use_llm:
            response = await self._answer_with_llm(query, context, sources)
            actual_method = response.method
            response.provider = self.llm_provider if actual_method == "llm" else "rule_based"
            response.model = self.llm_model if actual_method == "llm" else "rule_based"
        else:
            response = await self._answer_with_fallback(query, context, sources)
            response.method = "rule_based"
            response.provider = "rule_based"
            response.model = self.llm_model

        # Add disclaimer for rule-based
        if response.method == "rule_based":
            response.disclaimer = (
                "This response is generated from structured application data "
                "using deterministic rules. No LLM was used."
            )

        return response

    async def _answer_with_llm(
        self,
        query: str,
        context: Dict[str, Any],
        sources: List[str]
    ) -> AssistantResponse:
        """Generate answer using LLM adapter"""
        # Build messages
        messages = [
            LLMMessage(role="system", content=self.SYSTEM_PROMPT),
            LLMMessage(role="system", content=self._build_context_prompt(context)),
            LLMMessage(role="user", content=query),
        ]

        # Call LLM
        llm_response = await self.llm_adapter.generate(
            messages=messages,
            temperature=0.3,
            max_tokens=2000,
        )

        if not llm_response.success:
            logger.warning(f"LLM generation failed: {llm_response.error}, falling back")
            return await self._answer_with_fallback(query, context, sources)

        # Add source citations
        answer = self._add_citations(llm_response.content, sources)

        return AssistantResponse(
            answer=answer,
            sources=sources,
            confidence=0.85,  # LLM confidence estimate
            method="llm",
        )

    async def _answer_with_fallback(
        self,
        query: str,
        context: Dict[str, Any],
        sources: List[str]
    ) -> AssistantResponse:
        """Generate answer using rule-based fallback"""
        answer = await self.fallback.answer(query, context, self.SYSTEM_PROMPT)

        # Determine confidence based on context availability
        confidence = 0.7 if context else 0.4

        return AssistantResponse(
            answer=answer,
            sources=sources,
            confidence=confidence,
            method="rule_based",
        )

    def _build_context_prompt(self, context: Dict[str, Any]) -> str:
        """Build context injection for LLM"""
        import json

        # Limit context size for token limits
        limited_context = self._limit_context_size(context)
        context_str = json.dumps(limited_context, default=str, indent=2)

        return f"""CONTEXT DATA (JSON):
{context_str}

IMPORTANT: Only use the data above. Do not invent any figures. If information is not in the context, say "I don't have that information." """

    def _limit_context_size(self, context: Dict[str, Any], max_items: int = 10) -> Dict[str, Any]:
        """Limit context size to avoid token limits"""
        limited = {}
        for key, value in context.items():
            if isinstance(value, list):
                limited[key] = value[:max_items]
            else:
                limited[key] = value
        return limited

    def _add_citations(self, answer: str, sources: List[str]) -> str:
        """Add source citations to answer"""
        if not sources:
            return answer

        # Add source reference at the end
        source_list = "\n".join(f"  • {s}" for s in sources)
        return f"{answer}\n\n**Data Sources:**\n{source_list}"

    def _extract_sources(
        self,
        context: Dict[str, Any],
        hospital_id: Optional[UUID],
        medicine_id: Optional[UUID]
    ) -> List[str]:
        """Extract human-readable source descriptions"""
        sources = []

        if context.get("risk_assessments"):
            scope = f"Hospital {hospital_id}" if hospital_id else "Network-wide"
            sources.append(f"Stockout risk assessments ({scope})")

        if context.get("forecasts"):
            sources.append("Demand forecasts (ensemble model)")

        if context.get("expiring_batches"):
            sources.append("Expiry risk analysis")

        if context.get("donors"):
            sources.append("Donor eligibility analysis")

        if context.get("recommendations"):
            sources.append("Transfer recommendations (redistribution engine)")

        if context.get("procurement_recommendations"):
            sources.append("Procurement recommendations (procurement engine)")

        if context.get("inventory_summary"):
            sources.append("Inventory database")

        return sources

    async def get_suggested_questions(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None
    ) -> List[str]:
        """Get suggested questions based on current system state"""
        context = await self.context_builder.build_full_context(hospital_id, medicine_id)
        suggestions = []

        # Shortage-based suggestions
        critical_count = context.get("critical_count", 0)
        high_count = context.get("high_count", 0)
        if critical_count > 0:
            suggestions.append(f"There are {critical_count} critical shortage risks. Which hospitals are affected?")
        if high_count > 0:
            suggestions.append(f"{high_count} hospitals have high shortage risk. What are the recommended actions?")

        # Expiry-based suggestions
        expiring_30 = context.get("expiring_30_days", 0)
        if expiring_30 > 0:
            suggestions.append(f"{expiring_30} batches expiring within 30 days. Which medicines and hospitals?")

        # Transfer suggestions
        if context.get("recommendations"):
            suggestions.append("What are the current transfer recommendations for redistribution?")

        # Procurement suggestions
        if context.get("procurement_recommendations"):
            suggestions.append("What are the current procurement recommendations and cost comparisons?")

        # General suggestions
        suggestions.extend([
            "What is the current inventory status across the network?",
            "Which medicines have the highest demand forecast?",
            "Are there any potential donors for [medicine]?",
            "What would happen if demand increased by 50%?",
        ])

        return suggestions[:8]  # Limit to 8 suggestions

    async def explain_recommendation(
        self,
        recommendation_type: str,  # "transfer", "procurement", "forecast", "expiry"
        recommendation_id: str,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None
    ) -> str:
        """
        Generate detailed explanation for a specific recommendation.

        Args:
            recommendation_type: Type of recommendation
            recommendation_id: Identifier for the recommendation
            hospital_id: Optional hospital filter
            medicine_id: Optional medicine filter

        Returns:
            Detailed explanation string
        """
        context = await self.context_builder.build_full_context(hospital_id, medicine_id)

        query = f"Explain the {recommendation_type} recommendation with ID {recommendation_id}. Provide full rationale and data sources."

        response = await self.fallback.answer(query, context, self.SYSTEM_PROMPT)

        return response

    # Convenience methods for common queries
    async def get_shortage_summary(self, hospital_id: Optional[UUID] = None) -> str:
        """Get summary of shortage risks"""
        context = await self.context_builder.build_shortage_context(hospital_id)
        query = "Summarize the current shortage risks across the network."
        return await self.fallback.answer(query, context, self.SYSTEM_PROMPT)

    async def get_expiry_summary(self, hospital_id: Optional[UUID] = None) -> str:
        """Get summary of expiry risks"""
        context = await self.context_builder.build_expiry_context(hospital_id)
        query = "Summarize the current expiry risks."
        return await self.fallback.answer(query, context, self.SYSTEM_PROMPT)

    async def get_transfer_recommendations(
        self,
        medicine_id: Optional[UUID] = None,
        risk_threshold: int = 40
    ) -> str:
        """Get transfer recommendations"""
        context = await self.context_builder.build_transfer_context(medicine_id, risk_threshold)
        query = "What are the current transfer recommendations?"
        return await self.fallback.answer(query, context, self.SYSTEM_PROMPT)

    async def get_procurement_recommendations(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None
    ) -> str:
        """Get procurement recommendations"""
        context = await self.context_builder.build_procurement_context(hospital_id, medicine_id)
        query = "What are the current procurement recommendations with cost comparisons?"
        return await self.fallback.answer(query, context, self.SYSTEM_PROMPT)