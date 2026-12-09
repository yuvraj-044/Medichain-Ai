"""
LLM Adapter Interface

Provides a configurable interface for different LLM providers.
Supports OpenAI, Anthropic, and a rule-based fallback.
"""
import os
import json
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, AsyncGenerator
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Supported LLM providers"""
    GROQ = "groq"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    RULE_BASED = "rule_based"


@dataclass
class LLMResponse:
    """Standardized LLM response"""
    content: str
    provider: LLMProvider
    model: str
    tokens_used: Optional[int] = None
    success: bool = True
    error: Optional[str] = None


@dataclass
class LLMMessage:
    """Standardized message format"""
    role: str  # system, user, assistant
    content: str


class LLMAdapter(ABC):
    """Abstract base class for LLM adapters"""

    def __init__(self, model: str = "default", **kwargs):
        self.model = model
        self.config = kwargs

    @abstractmethod
    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        """Generate a response from the LLM"""
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        """Check if the LLM provider is available"""
        pass

    @property
    @abstractmethod
    def provider(self) -> LLMProvider:
        """Return the provider type"""
        pass


class OpenAIAdapter(LLMAdapter):
    """OpenAI GPT adapter"""

    def __init__(
        self,
        model: str = "gpt-4o",
        api_key: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model, **kwargs)
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._client = None

    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.OPENAI

    def _get_client(self):
        """Lazy initialization of OpenAI client"""
        if self._client is None:
            try:
                from openai import AsyncOpenAI
                self._client = AsyncOpenAI(api_key=self.api_key)
            except ImportError:
                logger.warning("OpenAI package not installed")
                return None
        return self._client

    async def is_available(self) -> bool:
        if not self.api_key:
            return False
        client = self._get_client()
        if client is None:
            return False
        try:
            # Quick health check
            await client.models.list()
            return True
        except Exception as e:
            logger.warning(f"OpenAI health check failed: {e}")
            return False

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        client = self._get_client()
        if client is None:
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error="OpenAI client not available"
            )

        try:
            openai_messages = [{"role": m.role, "content": m.content} for m in messages]
            response = await client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            return LLMResponse(
                content=response.choices[0].message.content or "",
                provider=self.provider,
                model=self.model,
                tokens_used=response.usage.total_tokens if response.usage else None,
                success=True
            )
        except Exception as e:
            logger.error(f"OpenAI generation failed: {e}")
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error=str(e)
            )


class AnthropicAdapter(LLMAdapter):
    """Anthropic Claude adapter"""

    def __init__(
        self,
        model: str = "claude-3-5-sonnet-20241022",
        api_key: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model, **kwargs)
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self._client = None

    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.ANTHROPIC

    def _get_client(self):
        """Lazy initialization of Anthropic client"""
        if self._client is None:
            try:
                from anthropic import AsyncAnthropic
                self._client = AsyncAnthropic(api_key=self.api_key)
            except ImportError:
                logger.warning("Anthropic package not installed")
                return None
        return self._client

    async def is_available(self) -> bool:
        if not self.api_key:
            return False
        client = self._get_client()
        if client is None:
            return False
        try:
            # Quick health check - just verify client can be created
            return True
        except Exception as e:
            logger.warning(f"Anthropic health check failed: {e}")
            return False

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        client = self._get_client()
        if client is None:
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error="Anthropic client not available"
            )

        try:
            # Convert messages - Anthropic uses system prompt separately
            system_prompt = ""
            user_messages = []
            for m in messages:
                if m.role == "system":
                    system_prompt = m.content
                else:
                    user_messages.append({"role": m.role, "content": m.content})

            response = await client.messages.create(
                model=self.model,
                system=system_prompt if system_prompt else None,
                messages=user_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            content = " ".join(block.text for block in response.content if hasattr(block, 'text'))
            return LLMResponse(
                content=content,
                provider=self.provider,
                model=self.model,
                tokens_used=response.usage.input_tokens + response.usage.output_tokens if response.usage else None,
                success=True
            )
        except Exception as e:
            logger.error(f"Anthropic generation failed: {e}")
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error=str(e)
            )


class GeminiAdapter(LLMAdapter):
    """Google Gemini REST API adapter (no external SDK required)"""

    def __init__(
        self,
        model: str = "gemini-2.5-flash",
        api_key: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model, **kwargs)
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")

    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.GEMINI

    async def is_available(self) -> bool:
        return bool(self.api_key)

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        if not self.api_key:
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error="GEMINI_API_KEY not configured",
            )

        try:
            import httpx
            system_parts = [m.content for m in messages if m.role == "system"]
            contents = [
                {
                    "role": "model" if m.role == "assistant" else "user",
                    "parts": [{"text": m.content}],
                }
                for m in messages
                if m.role != "system"
            ]
            payload = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            }
            if system_parts:
                payload["systemInstruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()

            candidates = data.get("candidates", [])
            text = ""
            if candidates:
                parts = candidates[0].get("content", {}).get("parts", [])
                text = "".join(p.get("text", "") for p in parts)
            return LLMResponse(
                content=text,
                provider=self.provider,
                model=self.model,
                success=bool(text),
                error=None if text else "Empty response from Gemini",
            )
        except Exception as e:
            logger.error(f"Gemini generation failed: {e}")
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error=str(e),
            )


class GroqAdapter(LLMAdapter):
    """Groq Cloud REST API adapter (OpenAI-compatible endpoint)"""

    def __init__(
        self,
        model: str = "llama-3.3-70b-versatile",
        api_key: Optional[str] = None,
        **kwargs
    ):
        super().__init__(model, **kwargs)
        self.api_key = api_key or os.getenv("GROQ_API_KEY")

    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.GROQ

    async def is_available(self) -> bool:
        return bool(self.api_key)

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        if not self.api_key:
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error="GROQ_API_KEY not configured",
            )

        try:
            import httpx
            payload = {
                "model": self.model,
                "messages": [{"role": m.role, "content": m.content} for m in messages],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers=headers,
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()

            choices = data.get("choices", [])
            text = choices[0].get("message", {}).get("content", "") if choices else ""
            usage = data.get("usage", {})
            return LLMResponse(
                content=text,
                provider=self.provider,
                model=self.model,
                tokens_used=usage.get("total_tokens"),
                success=bool(text),
                error=None if text else "Empty response from Groq",
            )
        except Exception as e:
            logger.error(f"Groq generation failed: {e}")
            return LLMResponse(
                content="",
                provider=self.provider,
                model=self.model,
                success=False,
                error=str(e),
            )


class RuleBasedAdapter(LLMAdapter):
    """Rule-based fallback adapter - no external API required"""

    def __init__(self, **kwargs):
        super().__init__("rule_based", **kwargs)

    @property
    def provider(self) -> LLMProvider:
        return LLMProvider.RULE_BASED

    async def is_available(self) -> bool:
        return True  # Always available

    async def generate(
        self,
        messages: List[LLMMessage],
        temperature: float = 0.3,
        max_tokens: int = 2000,
        **kwargs
    ) -> LLMResponse:
        # Extract context from messages
        system_prompt = ""
        user_query = ""
        context_data = {}

        for m in messages:
            if m.role == "system":
                system_prompt = m.content
            elif m.role == "user":
                user_query = m.content
            # Check for context data in system prompt
            if m.role == "system" and "CONTEXT:" in m.content:
                try:
                    context_str = m.content.split("CONTEXT:", 1)[1]
                    context_data = json.loads(context_str)
                except Exception:
                    pass

        # Generate rule-based response
        response = self._generate_rule_response(user_query, context_data, system_prompt)

        return LLMResponse(
            content=response,
            provider=self.provider,
            model=self.model,
            tokens_used=None,
            success=True
        )

    def _generate_rule_response(
        self,
        query: str,
        context: Dict[str, Any],
        system_prompt: str
    ) -> str:
        """Generate response using rule-based logic"""
        query_lower = query.lower()

        # Shortage risks
        if any(kw in query_lower for kw in ["shortage", "stockout", "out of stock", "risk"]):
            return self._answer_shortage_risk(context)

        # Medicine demand
        if any(kw in query_lower for kw in ["demand", "consumption", "usage", "forecast"]):
            return self._answer_demand(context)

        # Expiry risks
        if any(kw in query_lower for kw in ["expiry", "expir", "expire"]):
            return self._answer_expiry(context)

        # Potential donors
        if any(kw in query_lower for kw in ["donor", "donate", "transfer from", "surplus"]):
            return self._answer_donors(context)

        # Transfer proposals
        if any(kw in query_lower for kw in ["transfer", "redistribute", "move"]):
            return self._answer_transfers(context)

        # Procurement recommendations
        if any(kw in query_lower for kw in ["procure", "purchase", "order", "buy", "supplier"]):
            return self._answer_procurement(context)

        # Inventory distribution
        if any(kw in query_lower for kw in ["inventory", "stock", "distribution", "availability"]):
            return self._answer_inventory(context)

        # General fallback
        return self._generate_general_response(query, context)

    def _answer_shortage_risk(self, context: Dict) -> str:
        """Answer questions about shortage risks"""
        lines = ["Based on current data analysis:"]

        # Get data from context
        risk_assessments = context.get("risk_assessments", [])
        critical_count = context.get("critical_count", 0)
        high_count = context.get("high_count", 0)

        if critical_count > 0 or high_count > 0:
            lines.append(f"\n⚠️ **{critical_count} CRITICAL** and **{high_count} HIGH** risk items detected across the network.")
        else:
            lines.append("\n✅ No critical or high-risk shortages detected at this time.")

        if risk_assessments:
            lines.append("\n**Top Risk Items:**")
            for i, risk in enumerate(risk_assessments[:5], 1):
                lines.append(
                    f"  {i}. {risk.get('medicine_name', 'Unknown')} at {risk.get('hospital_name', 'Unknown')}: "
                    f"{risk.get('risk_level', 'UNKNOWN')} ({risk.get('risk_score', 0)}/100) - "
                    f"{risk.get('days_of_supply', 0):.1f} days supply"
                )

        lines.append("\n*This analysis is based on current inventory levels, consumption forecasts, and safety stock requirements.*")
        return "\n".join(lines)

    def _answer_demand(self, context: Dict) -> str:
        """Answer questions about medicine demand"""
        lines = ["**Demand Analysis:**"]

        forecasts = context.get("forecasts", [])
        if forecasts:
            lines.append(f"\nFound {len(forecasts)} active forecasts:")
            for f in forecasts[:5]:
                lines.append(
                    f"  • {f.get('medicine_name', 'Unknown')} at {f.get('hospital_name', 'Unknown')}: "
                    f"{f.get('avg_daily_demand', 0):.1f} units/day average"
                )
        else:
            lines.append("\nNo active forecasts available in current context.")

        summary = context.get("demand_summary", {})
        if summary:
            lines.append(f"\n**Network Summary:**")
            lines.append(f"  • Total medicines tracked: {summary.get('total_medicines', 0)}")
            lines.append(f"  • Average daily consumption: {summary.get('avg_daily_consumption', 0):.1f} units")

        lines.append("\n*Demand predictions use ensemble forecasting (SMA, WMA, Holt-Winters) on historical consumption data.*")
        return "\n".join(lines)

    def _answer_expiry(self, context: Dict) -> str:
        """Answer questions about expiry risks"""
        lines = ["**Expiry Risk Analysis:**"]

        expiring = context.get("expiring_batches", [])
        expiring_30 = context.get("expiring_30_days", 0)
        expiring_60 = context.get("expiring_60_days", 0)
        expiring_90 = context.get("expiring_90_days", 0)
        total_value = context.get("total_expiring_value", 0)

        if expiring_30 > 0:
            lines.append(f"\n🚨 **{expiring_30} batches expiring within 30 days**")
        if expiring_60 > 0:
            lines.append(f"⚠️ **{expiring_60} batches expiring within 60 days**")
        if expiring_90 > 0:
            lines.append(f"📋 **{expiring_90} batches expiring within 90 days**")

        if total_value > 0:
            lines.append(f"\n**Total value at risk: ${total_value:,.2f}**")

        if expiring:
            lines.append("\n**Batches at Highest Risk:**")
            for batch in expiring[:5]:
                lines.append(
                    f"  • {batch.get('batch_number', 'Unknown')} ({batch.get('medicine_name', 'Unknown')}) "
                    f"at {batch.get('hospital_name', 'Unknown')}: "
                    f"{batch.get('quantity', 0)} units, {batch.get('days_to_expiry', 0)} days to expiry"
                )

        lines.append("\n*FEFO (First Expired First Out) consumption order recommended to minimize waste.*")
        return "\n".join(lines)

    def _answer_donors(self, context: Dict) -> str:
        """Answer questions about potential donors"""
        lines = ["**Potential Donor Analysis:**"]

        donors = context.get("donors", [])
        if donors:
            lines.append(f"\nFound {len(donors)} eligible donors:")
            for d in donors[:5]:
                lines.append(
                    f"  • {d.get('hospital_name', 'Unknown')}: "
                    f"{d.get('transferable_stock', 0)} units transferable "
                    f"(of {d.get('available_stock', 0)} available) - "
                    f"{d.get('daily_demand', 0):.1f} units/day demand"
                )
        else:
            lines.append("\nNo eligible donors found for the specified criteria.")

        lines.append("\n*Donors are filtered by: available stock > protected requirements (safety stock + lead time demand), transport feasibility, and storage compatibility.*")
        return "\n".join(lines)

    def _answer_transfers(self, context: Dict) -> str:
        """Answer questions about transfer proposals"""
        lines = ["**Transfer Recommendations:**"]

        recommendations = context.get("recommendations", [])
        if recommendations:
            lines.append(f"\n{len(recommendations)} transfer recommendations generated:")
            for r in recommendations[:5]:
                lines.append(
                    f"  • {r.get('medicine_name', 'Unknown')}: "
                    f"{r.get('donor_name', 'Unknown')} → {r.get('recipient_name', 'Unknown')} "
                    f"({r.get('proposed_qty', 0)} units, {r.get('priority', 'NORMAL')} priority)"
                )

                # Add rationale if available
                rationale = r.get("rationale", "")
                if rationale:
                    lines.append(f"    Rationale: {rationale}")
        else:
            lines.append("\nNo transfer recommendations at this time.")

        lines.append("\n*All transfers validated against business rules: no expired stock, no reserved stock, donor protected requirements maintained, transport feasible.*")
        return "\n".join(lines)

    def _answer_procurement(self, context: Dict) -> str:
        """Answer questions about procurement recommendations"""
        lines = ["**Procurement Recommendations:**"]

        recommendations = context.get("procurement_recommendations", [])
        if recommendations:
            lines.append(f"\n{len(recommendations)} procurement recommendations:")
            for r in recommendations[:5]:
                lines.append(
                    f"  • {r.get('medicine_name', 'Unknown')} at {r.get('hospital_name', 'Unknown')}: "
                    f"Order {r.get('suggested_qty', 0)} units "
                    f"({r.get('urgency', 'STANDARD')} urgency) - "
                    f"Est. cost: ${r.get('estimated_cost', 0):,.2f}"
                )

                # Add scenario comparison if available
                if r.get("scenario_comparison"):
                    sc = r["scenario_comparison"]
                    lines.append(
                        f"    Scenario A (Full Purchase): ${sc.get('scenario_a_cost', 0):,.2f} | "
                        f"Scenario B (Redistribute+Purchase): ${sc.get('scenario_b_cost', 0):,.2f} | "
                        f"Recommended: {sc.get('recommended_strategy', 'N/A')}"
                    )
        else:
            lines.append("\nNo procurement recommendations at this time.")

        lines.append("\n*Recommendations include: reorder point, safety stock, EOQ, urgency classification, and Scenario A vs B comparison. No purchase orders are automatically created.*")
        return "\n".join(lines)

    def _answer_inventory(self, context: Dict) -> str:
        """Answer questions about inventory distribution"""
        lines = ["**Inventory Distribution:**"]

        summary = context.get("inventory_summary", {})
        if summary:
            lines.append(f"\n**Network Overview:**")
            lines.append(f"  • Total hospitals: {summary.get('total_hospitals', 0)}")
            lines.append(f"  • Total medicines: {summary.get('total_medicines', 0)}")
            lines.append(f"  • Total batches: {summary.get('total_batches', 0)}")
            lines.append(f"  • Total inventory value: ${summary.get('total_value', 0):,.2f}")

        low_stock = context.get("low_stock_items", [])
        if low_stock:
            lines.append(f"\n**Low Stock Items ({len(low_stock)}):**")
            for item in low_stock[:5]:
                lines.append(
                    f"  • {item.get('medicine_name', 'Unknown')} at {item.get('hospital_name', 'Unknown')}: "
                    f"{item.get('available_quantity', 0)} available "
                    f"(safety: {item.get('safety_stock', 0)})"
                )

        lines.append("\n*Inventory reflects available quantities (on-hand minus reserved). Batch-level tracking with expiry dates.*")
        return "\n".join(lines)

    def _generate_general_response(self, query: str, context: Dict) -> str:
        """Generate general response for unrecognized queries"""
        lines = [
            "I can help you with questions about:",
            "",
            "• **Shortage risks** - Current stockout risks across the network",
            "• **Medicine demand** - Consumption forecasts and trends",
            "• **Expiry risks** - Batches approaching expiration",
            "• **Potential donors** - Hospitals with surplus stock for transfer",
            "• **Transfer proposals** - AI-generated redistribution recommendations",
            "• **Procurement recommendations** - Order quantities, urgency, cost comparison",
            "• **Inventory distribution** - Current stock levels and availability",
            "",
            "Please ask a specific question about one of these topics.",
            "",
            "*Note: I only use factual data from the system. I don't invent figures or make clinical decisions.*"
        ]
        return "\n".join(lines)


def create_llm_adapter(
    provider: str = "rule_based",
    model: Optional[str] = None,
    **kwargs
) -> LLMAdapter:
    """
    Factory function to create LLM adapter.

    Args:
        provider: Provider name (openai, anthropic, rule_based)
        model: Model name (optional, uses provider default)
        **kwargs: Additional configuration (api_key, etc.)

    Returns:
        LLMAdapter instance
    """
    provider_lower = provider.lower()

    if provider_lower == "groq":
        return GroqAdapter(model=model or "llama-3.3-70b-versatile", **kwargs)
    elif provider_lower == "openai":
        return OpenAIAdapter(model=model or "gpt-4o", **kwargs)
    elif provider_lower == "anthropic":
        return AnthropicAdapter(model=model or "claude-3-5-sonnet-20241022", **kwargs)
    elif provider_lower == "gemini":
        return GeminiAdapter(model=model or "gemini-2.5-flash", **kwargs)
    elif provider_lower == "rule_based":
        return RuleBasedAdapter(**kwargs)
    else:
        logger.warning(f"Unknown provider '{provider}', falling back to rule-based")
        return RuleBasedAdapter(**kwargs)