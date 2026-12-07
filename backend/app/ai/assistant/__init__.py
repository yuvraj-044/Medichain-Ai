"""
AI Decision Assistant

Provides an intelligent assistant that answers questions using structured
application data. Features:
- LLM adapter for external AI providers
- Rule-based fallback for when LLM is unavailable
- Factual data retrieval from backend services
- Explanation generation for recommendations
"""
from app.ai.assistant.adapter import LLMAdapter, OpenAIAdapter, AnthropicAdapter, RuleBasedAdapter
from app.ai.assistant.service import AssistantService
from app.ai.assistant.fallback import RuleBasedFallback

__all__ = [
    "LLMAdapter",
    "OpenAIAdapter",
    "AnthropicAdapter",
    "RuleBasedAdapter",
    "AssistantService",
    "RuleBasedFallback",
]