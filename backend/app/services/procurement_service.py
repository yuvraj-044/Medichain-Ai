"""
Procurement Service

Business logic for intelligent procurement planning including:
- Reorder point and safety stock calculations
- Procurement recommendation generation
- Order consolidation and budget allocation
- Scenario comparison (Full Purchase vs Redistribute+Purchase)
- Procurement history tracking
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, date, timedelta
from uuid import UUID
from decimal import Decimal
from sqlalchemy import select, func, and_, or_, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload, joinedload

from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.inventory import InventoryBatch, Consumption
from app.models.procurement import Supplier
from app.models.user import User, UserRole
from app.services.inventory_service import InventoryService
from app.services.consumption_service import ConsumptionService
from app.ai.procurement import (
    ProcurementPlanner,
    ProcurementOptimizer,
    ProcurementUrgency,
    ProcurementStrategy,
    ProcurementRecommendation,
    ProcurementComparison,
    ConsolidatedOrder,
    BudgetAllocationResult,
    MultiHospitalPlan,
)
from app.schemas.procurement import (
    ReorderPointRequest,
    ReorderPointResponse,
    SafetyStockRequest,
    SafetyStockResponse,
    EOQRequest,
    EOQResponse,
    LeadTimeDemandRequest,
    LeadTimeDemandResponse,
    ProcurementRecommendationResponse,
    ProcurementComparisonResponse,
    DonorHospitalInfo,
    ConsolidatedOrderItem,
    ConsolidatedOrderResponse,
    OrderConsolidationResponse,
    BudgetAllocationRequest,
    BudgetAllocationResponse,
    MultiHospitalPlanResponse,
    GenerateRecommendationsRequest,
    GenerateRecommendationsResponse,
    ProcurementStatisticsResponse,
)
from app.core.exceptions import NotFoundError, ValidationError


class ProcurementService:
    """Service for procurement operations"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.inventory_service = InventoryService(db)
        self.consumption_service = ConsumptionService(db)
        self.planner = ProcurementPlanner()
        self.optimizer = ProcurementOptimizer(planner=self.planner)

    # =========================================================================
    # Basic Calculations (Expose AI algorithms via API)
    # =========================================================================

    def calculate_reorder_point(self, request: ReorderPointRequest) -> ReorderPointResponse:
        """Calculate reorder point with safety stock and service level adjustment"""
        result = self.planner.calculate_reorder_point(
            daily_demand=request.daily_demand,
            lead_time_days=request.lead_time_days,
            safety_stock=request.safety_stock,
        )
        return ReorderPointResponse(
            reorder_point=result.reorder_point,
            lead_time_demand=result.lead_time_demand,
            safety_stock=result.safety_stock,
            service_level_adjustment=result.service_level_adjustment,
            formula_used=result.formula_used,
        )

    def calculate_safety_stock(self, request: SafetyStockRequest) -> SafetyStockResponse:
        """Calculate safety stock based on demand variability and service level"""
        result = self.planner.calculate_safety_stock(
            daily_demand=request.daily_demand,
            lead_time_days=request.lead_time_days,
            service_level=request.service_level,
            demand_std=request.demand_std,
        )
        return SafetyStockResponse(
            safety_stock=result.safety_stock,
            demand_std=result.demand_std,
            lead_time_days=result.lead_time_days,
            service_level=result.service_level,
            z_score=result.z_score,
            formula_used=result.formula_used,
        )

    def calculate_eoq(self, request: EOQRequest) -> EOQResponse:
        """Calculate Economic Order Quantity"""
        result = self.planner.calculate_eoq(
            annual_demand=request.annual_demand,
            ordering_cost=request.ordering_cost,
            holding_cost_rate=request.holding_cost_rate,
            unit_cost=request.unit_cost,
        )
        return EOQResponse(
            eoq=result.eoq,
            annual_demand=result.annual_demand,
            ordering_cost=result.ordering_cost,
            holding_cost_rate=result.holding_cost_rate,
            unit_cost=result.unit_cost,
            formula_used=result.formula_used,
        )

    def predict_lead_time_demand(self, request: LeadTimeDemandRequest) -> LeadTimeDemandResponse:
        """Predict demand during lead time with confidence intervals"""
        result = self.planner.predict_lead_time_demand(
            daily_demand=request.daily_demand,
            lead_time_days=request.lead_time_days,
            demand_history=request.demand_history,
        )
        return LeadTimeDemandResponse(
            total_demand=result.total_demand,
            daily_demand=result.daily_demand,
            lead_time_days=result.lead_time_days,
            demand_distribution=[{"mean": m, "std": s} for m, s in result.demand_distribution],
            confidence_interval={"lower": result.confidence_interval[0], "upper": result.confidence_interval[1]},
        )

    # =========================================================================
    # Data Retrieval Helpers
    # =========================================================================

    async def _get_hospital(self, hospital_id: UUID) -> Hospital:
        """Get hospital by ID"""
        result = await self.db.execute(select(Hospital).where(Hospital.id == hospital_id))
        hospital = result.scalar_one_or_none()
        if not hospital:
            raise NotFoundError(f"Hospital {hospital_id} not found")
        return hospital

    async def _get_medicine(self, medicine_id: UUID) -> Medicine:
        """Get medicine by ID"""
        result = await self.db.execute(select(Medicine).where(Medicine.id == medicine_id))
        medicine = result.scalar_one_or_none()
        if not medicine:
            raise NotFoundError(f"Medicine {medicine_id} not found")
        return medicine

    async def _get_current_stock(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
    ) -> Tuple[int, int]:
        """Get current and available stock for a hospital-medicine pair"""
        result = await self.db.execute(
            select(InventoryBatch).where(
                and_(
                    InventoryBatch.hospital_id == hospital_id,
                    InventoryBatch.medicine_id == medicine_id,
                    InventoryBatch.quantity_on_hand > 0,
                )
            )
        )
        batches = result.scalars().all()

        current_stock = sum(b.quantity_on_hand for b in batches)
        available_stock = sum(b.quantity_on_hand - b.quantity_reserved for b in batches)

        return current_stock, available_stock

    async def _get_daily_demand(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        history_days: int = 90,
    ) -> Tuple[float, List[float]]:
        """Get average daily demand and history"""
        from datetime import date, timedelta
        end_date = date.today()
        start_date = end_date - timedelta(days=history_days)

        result, _ = await self.consumption_service.get_consumption_history(
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            start_date=start_date,
            end_date=end_date,
            page=1,
            size=1000,
        )
        if not result:
            return 0.0, []

        daily_values = [r.quantity for r in result]
        avg_demand = sum(daily_values) / len(daily_values) if daily_values else 0.0
        return avg_demand, daily_values

    async def _get_safety_stock(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
    ) -> int:
        """Get safety stock from hospital-medicine settings (placeholder)"""
        # In a real implementation, this would come from hospital-medicine preferences
        # For now, calculate it dynamically
        daily_demand, _ = await self._get_daily_demand(hospital_id, medicine_id)
        if daily_demand == 0:
            return 0

        # Use default lead time of 7 days
        lead_time = 7
        result = self.planner.calculate_safety_stock(daily_demand, lead_time)
        return result.safety_stock

    async def _get_lead_time(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
        supplier: Optional[Supplier] = None,
    ) -> int:
        """Get lead time for a hospital-medicine-supplier combination"""
        if supplier:
            return supplier.lead_time_days
        # Default lead time
        return 7

    async def _get_unit_cost(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
    ) -> Optional[float]:
        """Get unit cost for a medicine at a hospital"""
        # In a real implementation, this would come from procurement history or supplier pricing
        # For now, use a reasonable default based on medicine category
        medicine = await self._get_medicine(medicine_id)
        # Placeholder: return None to indicate cost not available
        return None

    async def _get_preferred_supplier(
        self,
        medicine_id: UUID,
    ) -> Optional[Supplier]:
        """Get preferred supplier for a medicine"""
        result = await self.db.execute(
            select(Supplier).where(
                and_(
                    Supplier.is_active == True,
                    Supplier.is_preferred == True,
                )
            ).order_by(Supplier.lead_time_days.asc())
        )
        return result.scalars().first()

    async def _get_transferable_from_network(
        self,
        hospital_id: UUID,
        medicine_id: UUID,
    ) -> int:
        """Get total stock available for transfer from other hospitals"""
        # Query other hospitals' available stock for this medicine
        result = await self.db.execute(
            select(InventoryBatch, Hospital.name)
            .join(Hospital, InventoryBatch.hospital_id == Hospital.id)
            .where(
                and_(
                    InventoryBatch.medicine_id == medicine_id,
                    InventoryBatch.hospital_id != hospital_id,
                    InventoryBatch.quantity_on_hand > InventoryBatch.quantity_reserved,
                    InventoryBatch.expiry_date > date.today() + timedelta(days=30),  # Not near expiry
                )
            )
        )
        batches = result.all()
        total = sum(b.InventoryBatch.quantity_on_hand - b.InventoryBatch.quantity_reserved for b in batches)
        return total

    # =========================================================================
    # Generate Recommendations
    # =========================================================================

    async def generate_recommendations(
        self,
        request: GenerateRecommendationsRequest,
    ) -> GenerateRecommendationsResponse:
        """Generate procurement recommendations for a hospital or network"""
        generated_at = datetime.utcnow()

        # Determine hospitals to process
        if request.hospital_id:
            hospitals = [await self._get_hospital(request.hospital_id)]
        else:
            result = await self.db.execute(select(Hospital).where(Hospital.is_active == True))
            hospitals = result.scalars().all()

        # Determine medicines to process
        if request.medicine_id:
            medicines = [await self._get_medicine(request.medicine_id)]
        else:
            result = await self.db.execute(select(Medicine).where(Medicine.is_active == True))
            medicines = result.scalars().all()

        all_recommendations = []
        all_comparisons = []

        for hospital in hospitals:
            for medicine in medicines:
                # Get data
                current_stock, available_stock = await self._get_current_stock(hospital.id, medicine.id)
                daily_demand, demand_history = await self._get_daily_demand(hospital.id, medicine.id)
                safety_stock = await self._get_safety_stock(hospital.id, medicine.id)
                lead_time = await self._get_lead_time(hospital.id, medicine.id)
                unit_cost = await self._get_unit_cost(hospital.id, medicine.id)
                supplier = await self._get_preferred_supplier(medicine.id)

                if daily_demand == 0:
                    if not request.include_adequate_stock:
                        continue

                # Generate recommendation
                rec = self.planner.generate_recommendation(
                    hospital=hospital,
                    medicine=medicine,
                    current_stock=current_stock,
                    available_stock=available_stock,
                    daily_demand=daily_demand,
                    safety_stock=safety_stock,
                    lead_time_days=lead_time,
                    unit_cost=unit_cost,
                    supplier=supplier,
                    demand_history=demand_history,
                )

                # Filter by urgency if specified
                if request.min_urgency:
                    urgency_order = {
                        ProcurementUrgency.ROUTINE: 1,
                        ProcurementUrgency.STANDARD: 2,
                        ProcurementUrgency.EXPEDITED: 3,
                        ProcurementUrgency.URGENT: 4,
                        ProcurementUrgency.EMERGENCY: 5,
                    }
                    if urgency_order.get(rec.urgency, 0) < urgency_order.get(request.min_urgency, 0):
                        continue

                # Only include if procurement is needed (or include_adequate_stock is true)
                needs_procurement = rec.projected_stock_at_lead_time < rec.safety_stock
                if needs_procurement or request.include_adequate_stock:
                    all_recommendations.append(rec)

                    # Generate comparison with redistribution
                    transferable = await self._get_transferable_from_network(hospital.id, medicine.id)
                    if transferable > 0 and needs_procurement:
                        comparison = self.optimizer.compare_procurement_strategies(
                            hospital=hospital,
                            medicine=medicine,
                            current_stock=current_stock,
                            available_stock=available_stock,
                            daily_demand=daily_demand,
                            safety_stock=safety_stock,
                            lead_time_days=lead_time,
                            unit_cost=unit_cost,
                            supplier=supplier,
                            transferable_from_network=transferable,
                        )
                        all_comparisons.append(comparison)

        # Convert to response schemas
        rec_responses = [self._to_recommendation_response(r) for r in all_recommendations]
        comp_responses = [self._to_comparison_response(c) for c in all_comparisons]

        # Aggregate statistics
        by_urgency: Dict[str, int] = {}
        for r in all_recommendations:
            by_urgency[r.urgency.value] = by_urgency.get(r.urgency.value, 0) + 1

        total_cost = sum(r.total_estimated_cost for r in all_recommendations)

        return GenerateRecommendationsResponse(
            hospital_id=request.hospital_id,
            hospital_name=hospitals[0].name if len(hospitals) == 1 else None,
            generated_at=generated_at,
            total_recommendations=len(all_recommendations),
            by_urgency=by_urgency,
            total_estimated_cost=total_cost,
            recommendations=rec_responses,
            comparisons=comp_responses,
        )

    def _to_recommendation_response(self, rec: ProcurementRecommendation) -> ProcurementRecommendationResponse:
        """Convert internal recommendation to API response"""
        return ProcurementRecommendationResponse(
            hospital_id=rec.hospital_id,
            hospital_name=rec.hospital_name,
            medicine_id=rec.medicine_id,
            medicine_name=rec.medicine_name,
            current_stock=rec.current_stock,
            available_stock=rec.available_stock,
            daily_demand=rec.daily_demand,
            lead_time_days=rec.lead_time_days,
            safety_stock=rec.safety_stock,
            reorder_point=rec.reorder_point,
            projected_stock_at_lead_time=rec.projected_stock_at_lead_time,
            predicted_lead_time_demand=LeadTimeDemandResponse(
                total_demand=rec.predicted_lead_time_demand.total_demand,
                daily_demand=rec.predicted_lead_time_demand.daily_demand,
                lead_time_days=rec.predicted_lead_time_demand.lead_time_days,
                demand_distribution=[{"mean": m, "std": s} for m, s in rec.predicted_lead_time_demand.demand_distribution],
                confidence_interval={"lower": rec.predicted_lead_time_demand.confidence_interval[0], "upper": rec.predicted_lead_time_demand.confidence_interval[1]},
            ),
            eoq=rec.eoq,
            suggested_quantity=rec.suggested_quantity,
            urgency=rec.urgency,
            priority_score=rec.priority_score,
            unit_cost=rec.unit_cost,
            total_estimated_cost=rec.total_estimated_cost,
            supplier_id=rec.supplier_id,
            supplier_name=rec.supplier_name,
            supplier_lead_time_days=rec.supplier_lead_time_days,
            supplier_min_order_qty=rec.supplier_min_order_qty,
            expected_delivery_date=rec.expected_delivery_date,
            rationale=rec.rationale,
            generated_at=rec.generated_at,
        )

    def _to_comparison_response(self, comp: ProcurementComparison) -> ProcurementComparisonResponse:
        """Convert internal comparison to API response"""
        donor_infos = []
        for donor in comp.donor_hospitals:
            if "hospital_id" in donor:
                donor_infos.append(DonorHospitalInfo(
                    hospital_id=donor["hospital_id"],
                    hospital_name=donor.get("hospital_name", "Unknown"),
                    available_quantity=donor.get("available_quantity", 0),
                    estimated_transfer_cost=donor.get("estimated_transfer_cost", 0),
                    transport_hours=donor.get("transport_hours", 24),
                ))

        return ProcurementComparisonResponse(
            hospital_id=comp.hospital_id,
            medicine_id=comp.medicine_id,
            medicine_name=comp.medicine_name,
            original_shortage=comp.original_shortage,
            scenario_a_purchase_qty=comp.scenario_a_purchase_qty,
            scenario_a_cost=comp.scenario_a_cost,
            scenario_a_supplier=comp.scenario_a_supplier,
            scenario_a_delivery_date=comp.scenario_a_delivery_date,
            transferable_stock=comp.transferable_stock,
            scenario_b_purchase_qty=comp.scenario_b_purchase_qty,
            scenario_b_cost=comp.scenario_b_cost,
            scenario_b_supplier=comp.scenario_b_supplier,
            scenario_b_delivery_date=comp.scenario_b_delivery_date,
            estimated_transfer_cost=comp.estimated_transfer_cost,
            total_scenario_b_cost=comp.total_scenario_b_cost,
            cost_difference=comp.cost_difference,
            recommended_strategy=comp.recommended_strategy,
            reason=comp.reason,
            donor_hospitals=donor_infos,
        )

    # =========================================================================
    # Order Consolidation
    # =========================================================================

    async def consolidate_orders(
        self,
        recommendations: List[ProcurementRecommendationResponse],
    ) -> OrderConsolidationResponse:
        """Consolidate procurement recommendations by supplier"""
        # Convert back to internal format
        internal_recs = [self._to_internal_recommendation(r) for r in recommendations]

        consolidated = self.optimizer.consolidate_orders(internal_recs)

        # Convert to response
        order_responses = []
        min_order_issues = []

        for order in consolidated:
            items = []
            for item in order.items:
                items.append(ConsolidatedOrderItem(
                    medicine_id=item.medicine_id,
                    medicine_name=item.medicine_name,
                    hospital_id=item.hospital_id,
                    hospital_name=item.hospital_name,
                    quantity=item.suggested_quantity,
                    unit_cost=item.unit_cost or 0,
                    total_cost=item.total_estimated_cost,
                    urgency=item.urgency,
                ))

            if not order.meets_minimum_order:
                min_order_issues.append(order.supplier_id)

            order_responses.append(ConsolidatedOrderResponse(
                supplier_id=order.supplier_id,
                supplier_name=order.supplier_name,
                items=items,
                total_quantity=order.total_quantity,
                total_cost=order.total_cost,
                minimum_order_value=order.minimum_order_value,
                meets_minimum_order=order.meets_minimum_order,
                expected_delivery_date=order.expected_delivery_date,
            ))

        return OrderConsolidationResponse(
            consolidated_orders=order_responses,
            total_items=len(recommendations),
            total_cost=sum(r.total_estimated_cost for r in recommendations),
            suppliers_with_min_order_issues=min_order_issues,
        )

    def _to_internal_recommendation(self, rec: ProcurementRecommendationResponse) -> ProcurementRecommendation:
        """Convert API response back to internal format"""
        return ProcurementRecommendation(
            hospital_id=rec.hospital_id,
            hospital_name=rec.hospital_name,
            medicine_id=rec.medicine_id,
            medicine_name=rec.medicine_name,
            current_stock=rec.current_stock,
            available_stock=rec.available_stock,
            daily_demand=rec.daily_demand,
            lead_time_days=rec.lead_time_days,
            safety_stock=rec.safety_stock,
            reorder_point=rec.reorder_point,
            projected_stock_at_lead_time=rec.projected_stock_at_lead_time,
            predicted_lead_time_demand=rec.predicted_lead_time_demand,
            eoq=rec.eoq,
            suggested_quantity=rec.suggested_quantity,
            urgency=rec.urgency,
            priority_score=rec.priority_score,
            unit_cost=rec.unit_cost,
            total_estimated_cost=rec.total_estimated_cost,
            supplier_id=rec.supplier_id,
            supplier_name=rec.supplier_name,
            supplier_lead_time_days=rec.supplier_lead_time_days,
            supplier_min_order_qty=rec.supplier_min_order_qty,
            expected_delivery_date=rec.expected_delivery_date,
            rationale=rec.rationale,
            generated_at=rec.generated_at,
        )

    # =========================================================================
    # Budget Allocation
    # =========================================================================

    async def allocate_budget(
        self,
        request: BudgetAllocationRequest,
    ) -> BudgetAllocationResponse:
        """Allocate limited budget to procurement recommendations"""
        internal_recs = [self._to_internal_recommendation(r) for r in request.recommendations]

        result = self.optimizer.allocate_budget(internal_recs, request.budget)

        return BudgetAllocationResponse(
            allocated_items=[self._to_recommendation_response(r) for r in result.allocated_items],
            deferred_items=[self._to_recommendation_response(r) for r in result.deferred_items],
            total_allocated_cost=result.total_allocated_cost,
            total_deferred_cost=result.total_deferred_cost,
            budget=result.budget,
            budget_utilization=result.budget_utilization,
        )

    # =========================================================================
    # Multi-Hospital Planning
    # =========================================================================

    async def generate_multi_hospital_plan(
        self,
        hospital_ids: Optional[List[UUID]] = None,
        medicine_ids: Optional[List[UUID]] = None,
    ) -> MultiHospitalPlanResponse:
        """Generate consolidated procurement plan for multiple hospitals"""
        # Get hospitals
        if hospital_ids:
            hospitals = []
            for hid in hospital_ids:
                hospitals.append(await self._get_hospital(hid))
        else:
            result = await self.db.execute(select(Hospital).where(Hospital.is_active == True))
            hospitals = result.scalars().all()

        # Get medicines
        if medicine_ids:
            medicines = []
            for mid in medicine_ids:
                medicines.append(await self._get_medicine(mid))
        else:
            result = await self.db.execute(select(Medicine).where(Medicine.is_active == True))
            medicines = result.scalars().all()

        # Get suppliers
        result = await self.db.execute(select(Supplier).where(Supplier.is_active == True))
        suppliers = result.scalars().all()

        # Build data structures
        inventory_by_hospital: Dict[UUID, List] = {}
        consumption_by_hospital: Dict[Tuple[UUID, UUID], List[float]] = {}
        safety_stock_by_hospital: Dict[Tuple[UUID, UUID], int] = {}
        lead_times_by_hospital: Dict[Tuple[UUID, UUID], int] = {}
        unit_costs: Dict[Tuple[UUID, UUID], float] = {}

        for hospital in hospitals:
            inventory_by_hospital[hospital.id] = []
            for medicine in medicines:
                # Get inventory
                current_stock, available_stock = await self._get_current_stock(hospital.id, medicine.id)
                # Note: We'd need actual batches here, using placeholder
                # For simplicity, we'll use the planner's generation which queries internally

                # Get consumption
                daily_demand, demand_history = await self._get_daily_demand(hospital.id, medicine.id)
                consumption_by_hospital[(hospital.id, medicine.id)] = demand_history

                # Get safety stock
                safety_stock_by_hospital[(hospital.id, medicine.id)] = await self._get_safety_stock(hospital.id, medicine.id)

                # Get lead time
                lead_times_by_hospital[(hospital.id, medicine.id)] = await self._get_lead_time(hospital.id, medicine.id)

                # Get unit cost
                cost = await self._get_unit_cost(hospital.id, medicine.id)
                if cost:
                    unit_costs[(hospital.id, medicine.id)] = cost

        # For this implementation, we'll use the simpler approach of generating recommendations per hospital
        # and then consolidating
        all_recommendations = []
        hospital_plans: Dict[UUID, List[ProcurementRecommendationResponse]] = {}

        for hospital in hospitals:
            hospital_plans[hospital.id] = []
            for medicine in medicines:
                current_stock, available_stock = await self._get_current_stock(hospital.id, medicine.id)
                daily_demand, demand_history = await self._get_daily_demand(hospital.id, medicine.id)
                safety_stock = await self._get_safety_stock(hospital.id, medicine.id)
                lead_time = await self._get_lead_time(hospital.id, medicine.id)
                unit_cost = await self._get_unit_cost(hospital.id, medicine.id)
                supplier = await self._get_preferred_supplier(medicine.id)

                if daily_demand == 0:
                    continue

                rec = self.planner.generate_recommendation(
                    hospital=hospital,
                    medicine=medicine,
                    current_stock=current_stock,
                    available_stock=available_stock,
                    daily_demand=daily_demand,
                    safety_stock=safety_stock,
                    lead_time_days=lead_time,
                    unit_cost=unit_cost,
                    supplier=supplier,
                    demand_history=demand_history,
                )

                needs_procurement = rec.projected_stock_at_lead_time < rec.safety_stock
                if needs_procurement:
                    rec_resp = self._to_recommendation_response(rec)
                    hospital_plans[hospital.id].append(rec_resp)
                    all_recommendations.append(rec)

        # Consolidate orders
        consolidated = self.optimizer.consolidate_orders(all_recommendations)

        order_responses = []
        by_supplier: Dict[str, float] = {}

        for order in consolidated:
            items = []
            for item in order.items:
                items.append(ConsolidatedOrderItem(
                    medicine_id=item.medicine_id,
                    medicine_name=item.medicine_name,
                    hospital_id=item.hospital_id,
                    hospital_name=item.hospital_name,
                    quantity=item.suggested_quantity,
                    unit_cost=item.unit_cost or 0,
                    total_cost=item.total_estimated_cost,
                    urgency=item.urgency,
                ))

            if order.supplier_id != UUID(int=0):
                by_supplier[str(order.supplier_id)] = by_supplier.get(str(order.supplier_id), 0) + order.total_cost

            order_responses.append(ConsolidatedOrderResponse(
                supplier_id=order.supplier_id,
                supplier_name=order.supplier_name,
                items=items,
                total_quantity=order.total_quantity,
                total_cost=order.total_cost,
                minimum_order_value=order.minimum_order_value,
                meets_minimum_order=order.meets_minimum_order,
                expected_delivery_date=order.expected_delivery_date,
            ))

        by_priority: Dict[str, int] = {}
        for rec in all_recommendations:
            by_priority[rec.urgency.value] = by_priority.get(rec.urgency.value, 0) + 1

        total_cost = sum(r.total_estimated_cost for r in all_recommendations)

        # Convert hospital plans to string-keyed dict
        hospital_plans_str = {str(k): v for k, v in hospital_plans.items()}

        return MultiHospitalPlanResponse(
            hospital_plans=hospital_plans_str,
            consolidated_orders=order_responses,
            total_estimated_cost=total_cost,
            total_items=len(all_recommendations),
            by_priority=by_priority,
            by_supplier=by_supplier,
            generated_at=datetime.utcnow(),
        )

    # =========================================================================
    # Statistics
    # =========================================================================

    async def get_statistics(
        self,
        hospital_id: Optional[UUID] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> ProcurementStatisticsResponse:
        """Get network-wide procurement statistics"""
        # This would typically query a procurement_recommendations table
        # For now, generate from current state
        if hospital_id:
            hospitals = [await self._get_hospital(hospital_id)]
        else:
            result = await self.db.execute(select(Hospital).where(Hospital.is_active == True))
            hospitals = result.scalars().all()

        result = await self.db.execute(select(Medicine).where(Medicine.is_active == True))
        medicines = result.scalars().all()

        result = await self.db.execute(select(Supplier).where(Supplier.is_active == True))
        suppliers = result.scalars().all()

        total_recs = 0
        total_cost = 0.0
        by_urgency: Dict[str, int] = {}
        by_hospital: List[Dict[str, Any]] = []
        by_medicine: List[Dict[str, Any]] = []
        by_supplier: List[Dict[str, Any]] = {}

        for hospital in hospitals:
            hospital_recs = 0
            hospital_cost = 0.0
            for medicine in medicines:
                current_stock, available_stock = await self._get_current_stock(hospital.id, medicine.id)
                daily_demand, _ = await self._get_daily_demand(hospital.id, medicine.id)

                if daily_demand == 0:
                    continue

                safety_stock = await self._get_safety_stock(hospital.id, medicine.id)
                lead_time = await self._get_lead_time(hospital.id, medicine.id)
                unit_cost = await self._get_unit_cost(hospital.id, medicine.id)
                supplier = await self._get_preferred_supplier(medicine.id)

                rec = self.planner.generate_recommendation(
                    hospital=hospital,
                    medicine=medicine,
                    current_stock=current_stock,
                    available_stock=available_stock,
                    daily_demand=daily_demand,
                    safety_stock=safety_stock,
                    lead_time_days=lead_time,
                    unit_cost=unit_cost,
                    supplier=supplier,
                )

                if rec.projected_stock_at_lead_time < rec.safety_stock:
                    hospital_recs += 1
                    hospital_cost += rec.total_estimated_cost
                    total_recs += 1
                    total_cost += rec.total_estimated_cost
                    by_urgency[rec.urgency.value] = by_urgency.get(rec.urgency.value, 0) + 1

                    supplier_name = supplier.name if supplier else "TBD"
                    by_supplier[supplier_name] = by_supplier.get(supplier_name, 0) + 1

            if hospital_recs > 0:
                by_hospital.append({
                    "hospital_id": str(hospital.id),
                    "hospital_name": hospital.name,
                    "recommendations": hospital_recs,
                    "estimated_cost": hospital_cost,
                })

        for medicine in medicines:
            med_recs = 0
            med_cost = 0.0
            for hospital in hospitals:
                current_stock, available_stock = await self._get_current_stock(hospital.id, medicine.id)
                daily_demand, _ = await self._get_daily_demand(hospital.id, medicine.id)

                if daily_demand == 0:
                    continue

                safety_stock = await self._get_safety_stock(hospital.id, medicine.id)
                lead_time = await self._get_lead_time(hospital.id, medicine.id)
                unit_cost = await self._get_unit_cost(hospital.id, medicine.id)
                supplier = await self._get_preferred_supplier(medicine.id)

                rec = self.planner.generate_recommendation(
                    hospital=hospital,
                    medicine=medicine,
                    current_stock=current_stock,
                    available_stock=available_stock,
                    daily_demand=daily_demand,
                    safety_stock=safety_stock,
                    lead_time_days=lead_time,
                    unit_cost=unit_cost,
                    supplier=supplier,
                )

                if rec.projected_stock_at_lead_time < rec.safety_stock:
                    med_recs += 1
                    med_cost += rec.total_estimated_cost

            if med_recs > 0:
                by_medicine.append({
                    "medicine_id": str(medicine.id),
                    "medicine_name": f"{medicine.generic_name} {medicine.strength}",
                    "recommendations": med_recs,
                    "estimated_cost": med_cost,
                })

        # Convert supplier stats
        supplier_stats = [{"supplier_name": k, "order_count": v} for k, v in by_supplier.items()]

        return ProcurementStatisticsResponse(
            analysis_date=date.today(),
            total_recommendations=total_recs,
            total_estimated_cost=total_cost,
            by_urgency=by_urgency,
            by_hospital=by_hospital,
            by_medicine=by_medicine,
            by_supplier=supplier_stats,
            budget_utilization=0.0,  # Would come from budget tracking
            avg_delivery_days=7.0,  # Average from suppliers
        )