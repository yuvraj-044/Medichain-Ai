"""
Rule-Based Fallback for AI Decision Assistant

Provides deterministic, explainable responses when LLM is unavailable.
Uses structured application data to answer questions without hallucination.
"""
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from app.ai.assistant.adapter import RuleBasedAdapter, LLMResponse, LLMMessage

logger = logging.getLogger(__name__)


@dataclass
class QueryIntent:
    """Detected intent from user query"""
    category: str  # shortage, demand, expiry, donors, transfers, procurement, inventory
    confidence: float
    entities: Dict[str, Any]  # Extracted entities (hospital, medicine, etc.)
    raw_query: str


class RuleBasedFallback:
    """
    Rule-based fallback system for the AI Decision Assistant.

    Provides factual, deterministic answers based on application data.
    Never invents figures or makes clinical decisions.
    """

    def __init__(self):
        self.adapter = RuleBasedAdapter()
        self.intent_patterns = self._build_intent_patterns()

    def _build_intent_patterns(self) -> Dict[str, List[str]]:
        """Build keyword patterns for intent detection"""
        return {
            "shortage": [
                "shortage", "stockout", "out of stock", "run out", "risk",
                "critical stock", "low stock", "deplete", "shortfall"
            ],
            "demand": [
                "demand", "consumption", "usage", "forecast", "predict",
                "trend", "how much", "daily", "average"
            ],
            "expiry": [
                "expiry", "expir", "expire", "expiration", "shelf life",
                "waste", "expiring", "near expiry"
            ],
            "donors": [
                "donor", "donate", "surplus", "extra stock", "give",
                "transfer from", "who has", "available at"
            ],
            "transfers": [
                "transfer", "redistribute", "move", "reallocate",
                "recommend transfer", "should we move"
            ],
            "procurement": [
                "procure", "purchase", "order", "buy", "supplier",
                "reorder", "eoq", "economic order", "how many to order"
            ],
            "inventory": [
                "inventory", "stock", "availability", "on hand",
                "distribution", "levels", "what do we have"
            ],
        }

    def detect_intent(self, query: str) -> QueryIntent:
        """Detect intent category from user query"""
        query_lower = query.lower()
        scores = {}

        for category, keywords in self.intent_patterns.items():
            score = sum(1 for kw in keywords if kw in query_lower)
            if score > 0:
                scores[category] = score

        if not scores:
            return QueryIntent(
                category="general",
                confidence=0.0,
                entities={},
                raw_query=query
            )

        # Get highest scoring category
        best_category = max(scores, key=scores.get)
        max_score = scores[best_category]

        # Normalize confidence (max reasonable score ~5)
        confidence = min(max_score / 5.0, 1.0)

        # Extract basic entities
        entities = self._extract_entities(query)

        return QueryIntent(
            category=best_category,
            confidence=confidence,
            entities=entities,
            raw_query=query
        )

    def _extract_entities(self, query: str) -> Dict[str, Any]:
        """Extract entities from query (simplified)"""
        entities = {}
        query_lower = query.lower()

        # This would be enhanced with NER in production
        # For now, look for common patterns
        return entities

    async def answer(
        self,
        query: str,
        context: Dict[str, Any],
        system_prompt: Optional[str] = None
    ) -> str:
        """
        Generate a rule-based answer to the query.

        Args:
            query: User's question
            context: Structured data from backend services
            system_prompt: Optional system prompt

        Returns:
            Formatted response string
        """
        # Use the adapter's generate method with context
        messages = []

        if system_prompt:
            messages.append(LLMMessage(role="system", content=system_prompt))

        # Inject context into system prompt for the adapter
        context_prompt = self._build_context_prompt(context)
        messages.append(LLMMessage(role="system", content=context_prompt))

        messages.append(LLMMessage(role="user", content=query))

        response = await self.adapter.generate(messages)
        return response.content

    def _build_context_prompt(self, context: Dict[str, Any]) -> str:
        """Build context injection for the adapter"""
        # The RuleBasedAdapter looks for "CONTEXT:" in system prompt
        import json
        context_str = json.dumps(context, default=str)
        return f"CONTEXT: {context_str}"

    def format_response(
        self,
        content: str,
        sources: List[str],
        confidence: float,
        disclaimer: bool = True
    ) -> Dict[str, Any]:
        """Format response with metadata"""
        result = {
            "answer": content,
            "sources": sources,
            "confidence": confidence,
            "method": "rule_based",
            "disclaimer": (
                "This response is generated from structured application data "
                "using deterministic rules. No LLM was used."
            ) if disclaimer else None
        }
        return result


class FallbackContextBuilder:
    """
    Builds context dictionaries from backend services for the fallback system.
    """

    def __init__(
        self,
        forecasting_service,
        redistribution_service,
        procurement_service,
        inventory_service,
        expiry_service,
        consumption_service,
    ):
        self.forecasting = forecasting_service
        self.redistribution = redistribution_service
        self.procurement = procurement_service
        self.inventory = inventory_service
        self.expiry = expiry_service
        self.consumption = consumption_service

    async def build_shortage_context(self, hospital_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Build context for shortage risk queries"""
        if hospital_id:
            risks = await self.forecasting.assess_all_stockout_risks(hospital_id, risk_threshold=0)
        else:
            risks = await self.forecasting.get_network_stockout_risks(risk_threshold=0)

        risk_list = []
        critical = 0
        high = 0
        for r in risks:
            risk_list.append({
                "hospital_id": str(r.hospital_id),
                "hospital_name": r.hospital_name,
                "medicine_id": str(r.medicine_id),
                "medicine_name": r.medicine_name,
                "current_stock": r.current_stock,
                "safety_stock": r.safety_stock,
                "avg_daily_demand": r.average_daily_demand,
                "days_of_supply": r.days_of_supply,
                "stockout_probability": r.stockout_probability,
                "risk_score": r.risk_score,
                "risk_level": r.risk_level,
                "stockout_date": r.stockout_date.isoformat() if r.stockout_date else None,
                "recommended_action": r.recommended_action,
            })
            if r.risk_level == "CRITICAL":
                critical += 1
            elif r.risk_level == "HIGH":
                high += 1

        return {
            "risk_assessments": risk_list,
            "critical_count": critical,
            "high_count": high,
            "total_assessed": len(risks),
        }

    async def build_demand_context(self, hospital_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Build context for demand/forecast queries"""
        if hospital_id:
            forecasts = await self.forecasting.forecast_all_medicines(hospital_id)
            forecast_list = []
            for med_id, forecast, history in forecasts:
                forecast_list.append({
                    "medicine_id": str(med_id),
                    "hospital_id": str(hospital_id),
                    "medicine_name": forecast.metadata.get("medicine_name", "Unknown"),
                    "hospital_name": forecast.metadata.get("hospital_name", "Unknown"),
                    "avg_daily_demand": sum(forecast.predictions) / len(forecast.predictions),
                    "total_predicted": sum(forecast.predictions),
                    "horizon_days": forecast.horizon_days,
                    "model": forecast.metadata.get("model", "ensemble"),
                    "confidence": forecast.confidence,
                    "mae": forecast.mae,
                })
        else:
            forecast_list = []

        # Network summary
        summary = {
            "total_medicines": len(forecast_list),
            "avg_daily_consumption": sum(f.get("avg_daily_demand", 0) for f in forecast_list) / max(len(forecast_list), 1),
        }

        return {
            "forecasts": forecast_list,
            "demand_summary": summary,
        }

    async def build_expiry_context(self, hospital_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Build context for expiry risk queries"""
        if hospital_id:
            analysis = await self.expiry.analyze_hospital_expiry(hospital_id)
            raw_batches = analysis.get("batches_at_risk", []) if isinstance(analysis, dict) else getattr(analysis, "batches_at_risk", [])
            expiring_batches = [
                b if isinstance(b, dict) else {
                    "batch_id": str(b.batch_id),
                    "batch_number": b.batch_number,
                    "medicine_id": str(b.medicine_id),
                    "medicine_name": b.medicine_name,
                    "hospital_id": str(b.hospital_id),
                    "hospital_name": b.hospital_name,
                    "available_quantity": b.available_quantity,
                    "days_to_expiry": b.days_to_expiry,
                    "expiring_value": float(getattr(b, "expiry_value", 0) or 0),
                    "risk_level": b.risk_level.value if hasattr(b.risk_level, "value") else str(b.risk_level),
                }
                for b in raw_batches
            ]
        else:
            expiring_batches = await self.expiry.get_network_expiry_risks(days=90)

        expiring_30 = len([b for b in expiring_batches if b.get("days_to_expiry", 999) <= 30])
        expiring_60 = len([b for b in expiring_batches if 30 < b.get("days_to_expiry", 999) <= 60])
        expiring_90 = len([b for b in expiring_batches if 60 < b.get("days_to_expiry", 999) <= 90])

        total_value = sum(b.get("expiring_value", 0) for b in expiring_batches)

        return {
            "expiring_batches": expiring_batches[:20],
            "expiring_30_days": expiring_30,
            "expiring_60_days": expiring_60,
            "expiring_90_days": expiring_90,
            "total_expiring_value": total_value,
        }

    async def build_donor_context(
        self,
        medicine_id: Optional[UUID] = None,
        exclude_hospital_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Build context for donor queries"""
        if medicine_id:
            donors = await self.redistribution.find_eligible_donors(
                medicine_id, exclude_hospital_id
            )
        else:
            donors = []

        return {
            "donors": donors,
        }

    async def build_transfer_context(
        self,
        medicine_id: Optional[UUID] = None,
        risk_threshold: int = 40
    ) -> Dict[str, Any]:
        """Build context for transfer queries"""
        if medicine_id:
            recs = await self.redistribution.match_donors_to_recipients(medicine_id, risk_threshold)
        else:
            recs = await self.redistribution.get_network_recommendations(risk_threshold=risk_threshold)

        rec_list = []
        for r in recs:
            rec_list.append({
                "medicine_name": r.medicine_name,
                "donor_name": r.donor.get("hospital_name", "Unknown"),
                "recipient_name": r.recipient.get("hospital_name", "Unknown"),
                "proposed_qty": r.proposed_transfer_qty,
                "priority": r.priority,
                "transport_hours": r.transport_hours,
                "estimated_cost": r.estimated_cost,
                "rationale": r.rationale,
            })

        return {
            "recommendations": rec_list,
        }

    async def build_procurement_context(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Build context for procurement queries"""
        if hospital_id:
            request = type('obj', (object,), {
                'hospital_id': hospital_id,
                'medicine_id': medicine_id,
                'include_adequate_stock': False,
            })()
            result = await self.procurement.generate_recommendations(request)
            recs = result.recommendations
        else:
            recs = []

        rec_list = []
        for r in recs:
            rec_list.append({
                "hospital_name": r.hospital_name,
                "medicine_name": r.medicine_name,
                "suggested_qty": r.suggested_quantity,
                "urgency": r.urgency.value if hasattr(r.urgency, 'value') else str(r.urgency),
                "unit_cost": r.unit_cost,
                "estimated_cost": r.total_estimated_cost,
                "supplier_name": r.supplier_name,
                "expected_delivery": r.expected_delivery_date.isoformat() if r.expected_delivery_date else None,
                "rationale": r.rationale,
                "scenario_comparison": {
                    "scenario_a_cost": r.comparison.scenario_a_cost if r.comparison else None,
                    "scenario_b_cost": r.comparison.total_scenario_b_cost if r.comparison else None,
                    "recommended_strategy": r.comparison.recommended_strategy.value if r.comparison and r.comparison.recommended_strategy else None,
                } if r.comparison else None,
            })

        return {
            "procurement_recommendations": rec_list,
        }

    async def build_inventory_context(self, hospital_id: Optional[UUID] = None) -> Dict[str, Any]:
        """Build context for inventory queries"""
        if hospital_id:
            items, total = await self.inventory.get_hospital_inventory(hospital_id, page=1, size=100)
        else:
            items, total = await self.inventory.get_network_inventory(page=1, size=200)

        total_batches = 0
        total_value = 0.0
        for item in items:
            batches = getattr(item, "batches", None)
            if batches is not None:
                total_batches += len(batches)
                total_value += sum(float(b.unit_cost or 0) * (b.quantity_on_hand or 0) for b in batches)
            else:
                total_batches += int(getattr(item, "batch_count", 1) or 0)
                total_value += float(getattr(item, "total_value", 0) or 0)

        summary = {
            "total_hospitals": 1 if hospital_id else "network",
            "total_medicines": len(items),
            "total_batches": total_batches,
            "total_value": round(total_value, 2),
        }

        low_stock = [
            {
                "hospital_name": getattr(item, "hospital_name", "Assigned Facility"),
                "medicine_name": getattr(item, "medicine_name", "Medicine"),
                "available_quantity": getattr(item, "available_quantity", 0),
                "safety_stock": getattr(item, "safety_stock", 0) or 0,
            }
            for item in items
            if (getattr(item, "available_quantity", 0) or 0) <= (getattr(item, "safety_stock", 0) or 0)
        ][:10]

        return {
            "inventory_summary": summary,
            "low_stock_items": low_stock,
        }

    async def build_full_context(
        self,
        hospital_id: Optional[UUID] = None,
        medicine_id: Optional[UUID] = None
    ) -> Dict[str, Any]:
        """Build comprehensive context for general queries"""
        context = {}

        # Build all contexts in parallel would be ideal, but sequential for simplicity
        context.update(await self.build_shortage_context(hospital_id))
        context.update(await self.build_demand_context(hospital_id))
        context.update(await self.build_expiry_context(hospital_id))
        context.update(await self.build_inventory_context(hospital_id))

        if medicine_id:
            context.update(await self.build_donor_context(medicine_id))
            context.update(await self.build_transfer_context(medicine_id))
            context.update(await self.build_procurement_context(hospital_id, medicine_id))

        return context