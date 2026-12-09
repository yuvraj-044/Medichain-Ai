"""
Tests for AI Decision Assistant

Tests the assistant service, LLM adapters, and rule-based fallback.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4
from datetime import datetime

from app.ai.assistant.adapter import (
    LLMAdapter,
    RuleBasedAdapter,
    OpenAIAdapter,
    AnthropicAdapter,
    create_llm_adapter,
    LLMProvider,
    LLMResponse,
    LLMMessage,
)
from app.ai.assistant.fallback import (
    RuleBasedFallback,
    FallbackContextBuilder,
    QueryIntent,
)
from app.ai.assistant.service import AssistantService, AssistantResponse


class TestLLMAdapter:
    """Test LLM adapter base and implementations"""

    def test_llm_message_creation(self):
        """Test LLMMessage dataclass"""
        msg = LLMMessage(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"

    def test_llm_response_creation(self):
        """Test LLMResponse dataclass"""
        resp = LLMResponse(
            content="Answer",
            success=True,
            provider="openai",
            model="gpt-4",
        )
        assert resp.content == "Answer"
        assert resp.success is True
        assert resp.provider == "openai"

    def test_llm_response_error(self):
        """Test LLMResponse with error"""
        resp = LLMResponse(
            content="",
            success=False,
            provider=LLMProvider.OPENAI,
            model="gpt-4",
            error="API key invalid",
        )
        assert resp.success is False
        assert resp.error == "API key invalid"

    @pytest.mark.asyncio
    async def test_rule_based_adapter_generate(self):
        """Test rule-based adapter generates response"""
        adapter = RuleBasedAdapter()

        messages = [
            LLMMessage(role="system", content="CONTEXT: {\"inventory_summary\": {\"total_hospitals\": 5}}"),
            LLMMessage(role="user", content="What is the stock level?"),
        ]

        response = await adapter.generate(messages)

        assert isinstance(response, LLMResponse)
        assert response.provider == LLMProvider.RULE_BASED
        assert response.model == "rule_based"
        assert response.success is True
        # "stock level" matches inventory keyword - should return inventory response
        assert "inventory" in response.content.lower() or "stock" in response.content.lower()

    @pytest.mark.asyncio
    async def test_rule_based_adapter_is_available(self):
        """Test rule-based adapter is always available"""
        adapter = RuleBasedAdapter()
        available = await adapter.is_available()
        assert available is True

    def test_create_llm_adapter_rule_based(self):
        """Test factory creates rule-based adapter"""
        adapter = create_llm_adapter(provider="rule_based")
        assert isinstance(adapter, RuleBasedAdapter)

    def test_create_llm_adapter_invalid(self):
        """Test factory falls back to rule-based for invalid provider"""
        import logging
        # The function logs a warning and falls back to rule-based
        adapter = create_llm_adapter(provider="invalid_provider")
        assert isinstance(adapter, RuleBasedAdapter)


class TestOpenAIAdapter:
    """Test OpenAI adapter (mocked)"""

    @pytest.mark.asyncio
    async def test_openai_adapter_mock(self):
        """Test OpenAI adapter with mocked client"""
        with patch("openai.AsyncOpenAI") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client

            mock_response = MagicMock()
            mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
            mock_response.usage = MagicMock(total_tokens=100)
            mock_client.chat.completions.create = AsyncMock(return_value=mock_response)

            adapter = OpenAIAdapter(api_key="test-key", model="gpt-4")
            response = await adapter.generate([
                LLMMessage(role="user", content="Hello")
            ])

            assert response.success is True
            assert response.content == "Test response"
            assert response.provider == LLMProvider.OPENAI
            assert response.model == "gpt-4"
            assert response.tokens_used == 100

    @pytest.mark.asyncio
    async def test_openai_adapter_error_handling(self):
        """Test OpenAI adapter handles errors"""
        with patch("openai.AsyncOpenAI") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value = mock_client
            mock_client.chat.completions.create = AsyncMock(side_effect=Exception("API Error"))

            adapter = OpenAIAdapter(api_key="test-key")
            response = await adapter.generate([
                LLMMessage(role="user", content="Hello")
            ])

            assert response.success is False
            assert "API Error" in response.error


class TestAnthropicAdapter:
    """Test Anthropic adapter (mocked)"""

    @pytest.mark.asyncio
    async def test_anthropic_adapter_mock(self):
        """Test Anthropic adapter with mocked client"""
        # Mock the module before it's imported
        import sys
        mock_anthropic = MagicMock()
        mock_client = AsyncMock()
        mock_anthropic.AsyncAnthropic.return_value = mock_client
        sys.modules['anthropic'] = mock_anthropic

        try:
            mock_response = MagicMock()
            mock_response.content = [MagicMock(text="Test response")]
            mock_response.usage = MagicMock(input_tokens=50, output_tokens=50)
            mock_client.messages.create = AsyncMock(return_value=mock_response)

            adapter = AnthropicAdapter(api_key="test-key", model="claude-3")
            response = await adapter.generate([
                LLMMessage(role="user", content="Hello")
            ])

            assert response.success is True
            assert response.content == "Test response"
            assert response.provider == LLMProvider.ANTHROPIC
            assert response.model == "claude-3"
            assert response.tokens_used == 100
        finally:
            # Clean up
            if 'anthropic' in sys.modules:
                del sys.modules['anthropic']


class TestQueryIntent:
    """Test query intent detection"""

    def test_detect_shortage_intent(self):
        """Test shortage intent detection"""
        fallback = RuleBasedFallback()

        query = "What is the stockout risk for insulin at Hospital A?"
        intent = fallback.detect_intent(query)

        assert intent.category == "shortage"
        assert intent.confidence > 0
        assert intent.raw_query == query

    def test_detect_demand_intent(self):
        """Test demand/forecast intent detection"""
        fallback = RuleBasedFallback()

        query = "What is the demand forecast for antibiotics?"
        intent = fallback.detect_intent(query)

        assert intent.category == "demand"
        assert intent.confidence > 0

    def test_detect_expiry_intent(self):
        """Test expiry intent detection"""
        fallback = RuleBasedFallback()

        query = "Which medicines are expiring within 30 days?"
        intent = fallback.detect_intent(query)

        assert intent.category == "expiry"
        assert intent.confidence > 0

    def test_detect_donor_intent(self):
        """Test donor intent detection"""
        fallback = RuleBasedFallback()

        query = "Who has surplus insulin to donate?"
        intent = fallback.detect_intent(query)

        assert intent.category == "donors"
        assert intent.confidence > 0

    def test_detect_transfer_intent(self):
        """Test transfer intent detection"""
        fallback = RuleBasedFallback()

        query = "What are the recommended transfers for redistribution?"
        intent = fallback.detect_intent(query)

        assert intent.category == "transfers"
        assert intent.confidence > 0

    def test_detect_procurement_intent(self):
        """Test procurement intent detection"""
        fallback = RuleBasedFallback()

        query = "What is the reorder quantity for Hospital A?"
        intent = fallback.detect_intent(query)

        assert intent.category == "procurement"
        assert intent.confidence > 0

    def test_detect_inventory_intent(self):
        """Test inventory intent detection"""
        fallback = RuleBasedFallback()

        query = "What is the current inventory level?"
        intent = fallback.detect_intent(query)

        assert intent.category == "inventory"
        assert intent.confidence > 0

    def test_unknown_intent(self):
        """Test unknown/low confidence intent"""
        fallback = RuleBasedFallback()

        query = "Hello world"
        intent = fallback.detect_intent(query)

        assert intent.category == "general"
        assert intent.confidence == 0.0


class TestRuleBasedFallback:
    """Test rule-based fallback responses"""

    @pytest.mark.asyncio
    async def test_answer_with_context(self):
        """Test fallback answer with context data"""
        fallback = RuleBasedFallback()

        context = {
            "risk_assessments": [
                {
                    "hospital_name": "Hospital A",
                    "medicine_name": "Insulin",
                    "risk_level": "CRITICAL",
                    "days_of_supply": 2,
                    "recommended_action": "Emergency transfer needed",
                }
            ],
            "critical_count": 1,
            "high_count": 0,
        }

        query = "What are the critical shortages?"
        response = await fallback.answer(query, context, "System prompt")

        assert isinstance(response, str)
        assert len(response) > 0
        # Should mention the critical shortage
        assert "critical" in response.lower() or "CRITICAL" in response

    @pytest.mark.asyncio
    async def test_answer_no_context(self):
        """Test fallback answer without context"""
        fallback = RuleBasedFallback()

        # Use a query that doesn't match any specific keyword to get general response
        query = "Hello, how are you?"
        response = await fallback.answer(query, {}, "System prompt")

        assert isinstance(response, str)
        assert len(response) > 0
        assert "don't have" in response.lower() or "no data" in response.lower() or "not available" in response.lower() or "help you with" in response.lower()

    def test_format_response(self):
        """Test response formatting"""
        fallback = RuleBasedFallback()

        formatted = fallback.format_response(
            content="Test answer",
            sources=["Source 1", "Source 2"],
            confidence=0.8,
            disclaimer=True,
        )

        assert formatted["answer"] == "Test answer"
        assert formatted["sources"] == ["Source 1", "Source 2"]
        assert formatted["confidence"] == 0.8
        assert formatted["method"] == "rule_based"
        assert formatted["disclaimer"] is not None


class TestFallbackContextBuilder:
    """Test context builder for fallback"""

    @pytest.mark.asyncio
    async def test_build_shortage_context(self):
        """Test building shortage context"""
        # Mock services
        mock_forecasting = AsyncMock()
        mock_risk = MagicMock()
        mock_risk.hospital_id = uuid4()
        mock_risk.hospital_name = "Hospital A"
        mock_risk.medicine_id = uuid4()
        mock_risk.medicine_name = "Insulin"
        mock_risk.current_stock = 10
        mock_risk.safety_stock = 50
        mock_risk.average_daily_demand = 5
        mock_risk.days_of_supply = 2
        mock_risk.stockout_probability = 0.9
        mock_risk.risk_score = 85
        mock_risk.risk_level = "CRITICAL"
        mock_risk.stockout_date = datetime.now()
        mock_risk.recommended_action = "Emergency transfer"

        mock_forecasting.assess_all_stockout_risks = AsyncMock(return_value=[mock_risk])
        mock_forecasting.get_network_stockout_risks = AsyncMock(return_value=[mock_risk])

        builder = FallbackContextBuilder(
            forecasting_service=mock_forecasting,
            redistribution_service=AsyncMock(),
            procurement_service=AsyncMock(),
            inventory_service=AsyncMock(),
            expiry_service=AsyncMock(),
            consumption_service=AsyncMock(),
        )

        context = await builder.build_shortage_context()

        assert "risk_assessments" in context
        assert len(context["risk_assessments"]) == 1
        assert context["critical_count"] == 1
        assert context["risk_assessments"][0]["risk_level"] == "CRITICAL"

    @pytest.mark.asyncio
    async def test_build_full_context(self):
        """Test building full context"""
        # Mock all services
        mock_forecasting = AsyncMock()
        mock_forecasting.assess_all_stockout_risks = AsyncMock(return_value=[])
        mock_forecasting.forecast_all_medicines = AsyncMock(return_value=[])
        mock_forecasting.get_network_stockout_risks = AsyncMock(return_value=[])

        mock_expiry = AsyncMock()
        mock_expiry.analyze_hospital_expiry = AsyncMock(return_value={"batches_at_risk": []})
        mock_expiry.get_network_expiry_risks = AsyncMock(return_value=[])

        mock_inventory = AsyncMock()
        mock_inventory.get_hospital_inventory = AsyncMock(return_value=([], 0))
        mock_inventory.get_network_inventory = AsyncMock(return_value=([], 0))

        mock_redistribution = AsyncMock()
        mock_redistribution.find_eligible_donors = AsyncMock(return_value=[])
        mock_redistribution.match_donors_to_recipients = AsyncMock(return_value=[])
        mock_redistribution.get_network_recommendations = AsyncMock(return_value=[])

        mock_procurement = AsyncMock()
        mock_procurement.generate_recommendations = AsyncMock(return_value=MagicMock(recommendations=[]))

        mock_consumption = AsyncMock()

        builder = FallbackContextBuilder(
            forecasting_service=mock_forecasting,
            redistribution_service=mock_redistribution,
            procurement_service=mock_procurement,
            inventory_service=mock_inventory,
            expiry_service=mock_expiry,
            consumption_service=mock_consumption,
        )

        context = await builder.build_full_context()

        # Should have all context keys
        assert "risk_assessments" in context
        assert "forecasts" in context
        assert "expiring_batches" in context
        assert "inventory_summary" in context


class TestAssistantService:
    """Test main assistant service"""

    @pytest.mark.asyncio
    async def test_assistant_service_init(self):
        """Test assistant service initialization"""
        mock_db = AsyncMock()

        with patch("app.ai.assistant.service.ForecastingService"), \
             patch("app.ai.assistant.service.RedistributionService"), \
             patch("app.ai.assistant.service.ProcurementService"), \
             patch("app.ai.assistant.service.InventoryService"), \
             patch("app.ai.assistant.service.ExpiryService"), \
             patch("app.ai.assistant.service.ConsumptionService"), \
             patch("app.ai.assistant.service.create_llm_adapter") as mock_create:

            mock_adapter = AsyncMock()
            mock_adapter.is_available = AsyncMock(return_value=True)
            mock_create.return_value = mock_adapter

            service = AssistantService(mock_db, llm_provider="rule_based")

            assert service.llm_provider == "rule_based"
            assert service.fallback is not None
            assert service.context_builder is not None

    @pytest.mark.asyncio
    async def test_ask_with_fallback(self):
        """Test ask method using fallback"""
        mock_db = AsyncMock()

        with patch("app.ai.assistant.service.ForecastingService"), \
             patch("app.ai.assistant.service.RedistributionService"), \
             patch("app.ai.assistant.service.ProcurementService"), \
             patch("app.ai.assistant.service.InventoryService"), \
             patch("app.ai.assistant.service.ExpiryService"), \
             patch("app.ai.assistant.service.ConsumptionService"), \
             patch("app.ai.assistant.service.create_llm_adapter") as mock_create:

            mock_adapter = AsyncMock()
            mock_adapter.is_available = AsyncMock(return_value=False)  # Force fallback
            mock_create.return_value = mock_adapter

            service = AssistantService(mock_db, llm_provider="openai")

            # Mock context builder
            service.context_builder.build_full_context = AsyncMock(return_value={
                "risk_assessments": [],
                "critical_count": 0,
            })

            response = await service.ask("What is the stock level?")

            assert isinstance(response, AssistantResponse)
            assert response.method == "rule_based"
            assert response.provider == "rule_based"

    @pytest.mark.asyncio
    async def test_get_suggested_questions(self):
        """Test suggested questions generation"""
        mock_db = AsyncMock()

        with patch("app.ai.assistant.service.ForecastingService"), \
             patch("app.ai.assistant.service.RedistributionService"), \
             patch("app.ai.assistant.service.ProcurementService"), \
             patch("app.ai.assistant.service.InventoryService"), \
             patch("app.ai.assistant.service.ExpiryService"), \
             patch("app.ai.assistant.service.ConsumptionService"), \
             patch("app.ai.assistant.service.create_llm_adapter") as mock_create:

            mock_adapter = AsyncMock()
            mock_adapter.is_available = AsyncMock(return_value=False)
            mock_create.return_value = mock_adapter

            service = AssistantService(mock_db)

            # Mock context with critical shortages
            service.context_builder.build_full_context = AsyncMock(return_value={
                "critical_count": 2,
                "high_count": 1,
                "expiring_30_days": 5,
                "recommendations": [],
                "procurement_recommendations": [],
            })

            suggestions = await service.get_suggested_questions()

            assert isinstance(suggestions, list)
            assert len(suggestions) > 0
            # Should have shortage-related suggestion
            assert any("critical" in s.lower() or "shortage" in s.lower() for s in suggestions)

    @pytest.mark.asyncio
    async def test_convenience_methods(self):
        """Test convenience methods"""
        mock_db = AsyncMock()

        with patch("app.ai.assistant.service.ForecastingService"), \
             patch("app.ai.assistant.service.RedistributionService"), \
             patch("app.ai.assistant.service.ProcurementService"), \
             patch("app.ai.assistant.service.InventoryService"), \
             patch("app.ai.assistant.service.ExpiryService"), \
             patch("app.ai.assistant.service.ConsumptionService"), \
             patch("app.ai.assistant.service.create_llm_adapter") as mock_create:

            mock_adapter = AsyncMock()
            mock_adapter.is_available = AsyncMock(return_value=False)
            mock_create.return_value = mock_adapter

            service = AssistantService(mock_db)

            service.context_builder.build_shortage_context = AsyncMock(return_value={"risk_assessments": []})
            service.context_builder.build_expiry_context = AsyncMock(return_value={"expiring_batches": []})
            service.context_builder.build_transfer_context = AsyncMock(return_value={"recommendations": []})
            service.context_builder.build_procurement_context = AsyncMock(return_value={"procurement_recommendations": []})

            shortage_summary = await service.get_shortage_summary()
            assert isinstance(shortage_summary, str)

            expiry_summary = await service.get_expiry_summary()
            assert isinstance(expiry_summary, str)

            transfer_recs = await service.get_transfer_recommendations()
            assert isinstance(transfer_recs, str)

            procurement_recs = await service.get_procurement_recommendations()
            assert isinstance(procurement_recs, str)


class TestAssistantResponse:
    """Test AssistantResponse dataclass"""

    def test_response_to_dict(self):
        """Test response serialization"""
        response = AssistantResponse(
            answer="Test answer",
            sources=["Source 1"],
            confidence=0.9,
            method="llm",
            provider="openai",
            model="gpt-4",
            disclaimer=None,
            timestamp=datetime(2024, 1, 1, 12, 0, 0),
        )

        data = response.to_dict()

        assert data["answer"] == "Test answer"
        assert data["sources"] == ["Source 1"]
        assert data["confidence"] == 0.9
        assert data["method"] == "llm"
        assert data["provider"] == "openai"
        assert data["model"] == "gpt-4"
        assert data["timestamp"] == "2024-01-01T12:00:00"


class TestGroqAdapterAndResolver:
    """Verify Groq Cloud adapter and _resolve_provider priority"""

    @pytest.mark.asyncio
    async def test_groq_adapter_missing_key_returns_unavailable(self):
        from app.ai.assistant.adapter import GroqAdapter, LLMMessage, LLMProvider

        adapter = GroqAdapter(api_key="")
        assert adapter.provider == LLMProvider.GROQ
        assert await adapter.is_available() is False
        res = await adapter.generate([LLMMessage(role="user", content="hello")])
        assert res.success is False
        assert "GROQ_API_KEY" in (res.error or "")

    @pytest.mark.asyncio
    async def test_groq_adapter_factory_and_provider_resolution(self, monkeypatch):
        from app.ai.assistant.adapter import GroqAdapter, create_llm_adapter
        from app.api.v1.endpoints.ai_assistant import _resolve_provider
        from app.core.config import settings

        adapter = create_llm_adapter("groq", api_key="gsk_test_key")
        assert isinstance(adapter, GroqAdapter)
        assert adapter.model == "llama-3.3-70b-versatile"

        monkeypatch.setattr(settings, "LLM_PROVIDER", "auto")
        monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_key")
        monkeypatch.setattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
        provider, kwargs = _resolve_provider()
        assert provider == "groq"
        assert kwargs["api_key"] == "gsk_test_key"
        assert kwargs["llm_model"] == "llama-3.3-70b-versatile"

        # Ensure AssistantService initializes cleanly without 'model' kwarg collision
        svc = AssistantService(db=MagicMock(), llm_provider=provider, **kwargs)
        assert svc.llm_provider == "groq"
        assert svc.llm_model == "llama-3.3-70b-versatile"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])