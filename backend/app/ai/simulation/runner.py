"""
Simulation Runner

Executes isolated simulation runs on copied inventory data.
Never modifies original application inventory.
Recalculates shortages, redistribution, procurement.
Shows before/after results.
Supports reset and multiple independent runs.
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from uuid import UUID
from decimal import Decimal
from collections import defaultdict
from enum import Enum

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.simulation import Simulation, SimInventory, SimulationStatus, ScenarioType
from app.models.hospital import Hospital
from app.models.medicine import Medicine
from app.models.inventory import InventoryBatch
from app.models.procurement import Supplier
from app.ai.simulation.scenarios import (
    ScenarioConfig,
    DemandSurgeScenario,
    SupplyDisruptionScenario,
    FacilityOutageScenario,
    CombinedScenario,
)
from app.ai.forecasting import (
    EnsembleForecaster,
    prepare_consumption_series,
    ForecastResult,
)
from app.ai.stockout import assess_stockout_risk, RiskAssessment
from app.ai.explanation import generate_forecast_explanation

logger = logging.getLogger(__name__)


class SimulationEventType(str, Enum):
    """Types of simulation events"""
    STOCKOUT = "STOCKOUT"
    TRANSFER_PROPOSED = "TRANSFER_PROPOSED"
    TRANSFER_EXECUTED = "TRANSFER_EXECUTED"
    PROCUREMENT_ORDERED = "PROCUREMENT_ORDERED"
    PROCUREMENT_RECEIVED = "PROCUREMENT_RECEIVED"
    EXPIRY = "EXPIRY"
    FACILITY_OUTAGE_START = "FACILITY_OUTAGE_START"
    FACILITY_OUTAGE_END = "FACILITY_OUTAGE_END"


@dataclass
class SimulationEvent:
    """Event recorded during simulation"""
    day: int
    event_type: SimulationEventType
    hospital_id: UUID
    medicine_id: UUID
    details: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class SimBatch:
    """Simulation inventory batch"""
    id: UUID
    hospital_id: UUID
    medicine_id: UUID
    batch_number: str
    quantity_on_hand: int
    quantity_reserved: int
    expiry_date: date
    unit_cost: Optional[float] = None

    @property
    def available_quantity(self) -> int:
        return self.quantity_on_hand - self.quantity_reserved


@dataclass
class HospitalSimState:
    """Simulation state for a single hospital"""
    hospital_id: UUID
    hospital_name: str
    latitude: float
    longitude: float
    safety_stock: Dict[str, int]
    procurement_lead_times: Dict[str, int]
    batches: Dict[UUID, SimBatch] = field(default_factory=dict)  # batch_id -> SimBatch
    medicine_demand: Dict[UUID, List[float]] = field(default_factory=dict)  # medicine_id -> daily demand history
    daily_consumption: Dict[Tuple[UUID, int], float] = field(default_factory=dict)  # (medicine_id, day) -> consumed
    stockout_events: List[SimulationEvent] = field(default_factory=list)
    transfers_sent: List[Dict] = field(default_factory=list)
    transfers_received: List[Dict] = field(default_factory=list)
    procurement_orders: List[Dict] = field(default_factory=list)
    waste_from_expiry: int = 0


@dataclass
class SimulationState:
    """Complete simulation state"""
    scenario_id: UUID
    scenario_config: ScenarioConfig
    current_day: int = 0
    hospitals: Dict[UUID, HospitalSimState] = field(default_factory=dict)
    medicines: Dict[UUID, Medicine] = field(default_factory=dict)
    suppliers: Dict[UUID, Supplier] = field(default_factory=dict)
    events: List[SimulationEvent] = field(default_factory=list)
    active_transfers: List[Dict] = field(default_factory=list)  # In-transit transfers
    daily_snapshots: List[Dict] = field(default_factory=list)


@dataclass
class HospitalSimulationResult:
    """Per-hospital simulation results"""
    hospital_id: UUID
    hospital_name: str
    initial_total_stock: int
    final_total_stock: int
    peak_shortage_units: int
    days_with_shortage: int
    stockout_events: int
    transfers_received: int
    transfers_sent: int
    procurement_received: int
    waste_from_expiry: int
    cost_impact: float
    medicine_details: List[Dict[str, Any]]


@dataclass
class MedicineSimulationResult:
    """Per-medicine simulation results"""
    medicine_id: UUID
    medicine_name: str
    hospitals_affected: int
    total_initial_stock: int
    total_final_stock: int
    network_shortage_peak: int
    network_days_short: int
    transfers_executed: int
    procurement_executed: int
    criticality: str


@dataclass
class TransferNetworkResult:
    """Transfer network results"""
    total_proposed: int
    total_executed: int
    total_quantity: int
    avg_transport_hours: float
    completion_rate: float
    donor_utilization: Dict[UUID, float]
    recipient_coverage: Dict[UUID, float]


@dataclass
class ProcurementResult:
    """Procurement results"""
    total_orders: int
    total_quantity: int
    total_cost: float
    by_supplier: Dict[UUID, Dict]
    by_urgency: Dict[str, int]


@dataclass
class DailySnapshot:
    """Daily simulation snapshot for charts"""
    day: int
    date: date
    total_network_stock: int
    total_shortages: int
    hospitals_at_risk: int
    transfers_in_transit: int
    procurement_pending: int


@dataclass
class ActionItem:
    """Action item from simulation"""
    priority: str  # CRITICAL, HIGH, MEDIUM, LOW
    category: str  # TRANSFER, PROCUREMENT, MONITOR, EXPIRY
    description: str
    hospital_id: Optional[UUID] = None
    medicine_id: Optional[UUID] = None
    estimated_cost: float = 0.0


@dataclass
class SimulationResult:
    """Complete simulation results"""
    scenario_id: UUID
    scenario_name: str
    status: str
    duration_seconds: float

    # Network summary
    total_hospitals: int
    medicines_affected: int
    projected_stockouts: int
    critical_gaps: int
    recommended_transfers: int
    emergency_procurement_needed: int
    estimated_cost: float

    # Detailed results
    hospital_results: List[HospitalSimulationResult]
    medicine_results: List[MedicineSimulationResult]
    transfer_network: TransferNetworkResult
    procurement_plan: ProcurementResult
    daily_snapshots: List[DailySnapshot]

    # Insights
    key_findings: List[str]
    action_items: List[ActionItem]

    started_at: datetime
    completed_at: datetime


class SimulationRunner:
    """
    Runs emergency simulations on isolated data.

    Features:
    - Copy-on-write: Initial state copied from production
    - No side effects: Production inventory never modified
    - Configurable parameters: Demand, inventory, supplier delays, transport, etc.
    - Recalculates: Shortages, redistribution, procurement
    - Before/after: Comparison with baseline
    - Reset support: Re-initialize from production
    - Multiple runs: Independent simulation instances
    """

    def __init__(self, db: AsyncSession):
        self.db = db
        self.config = {
            "max_duration_days": 90,
            "recommendation_frequency_days": 1,
            "emergency_auto_approve": True,
            "protected_days_of_supply": 7,
            "max_transfer_expiry_days": 60,
            "max_transport_hours": 72,
            "stockout_risk_threshold": 60,
            "procurement_lead_time_buffer_days": 2,
            "consumption_smoothing_days": 7,
            "expiry_check_enabled": True,
            "fefo_enforcement": True,
        }

    # =========================================================================
    # Initialization
    # =========================================================================

    async def initialize_simulation(
        self,
        scenario_id: UUID,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationState:
        """
        Copy production state to simulation tables.

        Args:
            scenario_id: Simulation scenario ID
            affected_hospital_ids: Specific hospitals to include (None = all)
            affected_medicine_ids: Specific medicines to include (None = all)

        Returns:
            Initialized SimulationState
        """
        # Get scenario config
        scenario = await self.db.get(Simulation, scenario_id)
        if not scenario:
            raise ValueError(f"Scenario {scenario_id} not found")

        config = ScenarioConfig.from_dict(scenario.config)

        # Determine affected hospitals
        if affected_hospital_ids:
            hospitals = [await self.db.get(Hospital, h_id) for h_id in affected_hospital_ids]
            hospitals = [h for h in hospitals if h and not h.deleted_at]
        else:
            query = select(Hospital).where(
                Hospital.deleted_at.is_(None),
                Hospital.is_active == True
            )
            result = await self.db.execute(query)
            hospitals = result.scalars().all()

        # Determine affected medicines
        if affected_medicine_ids:
            medicines = {m.id: m for m in [await self.db.get(Medicine, m_id) for m_id in affected_medicine_ids] if m}
        else:
            query = select(Medicine).where(Medicine.deleted_at.is_(None))
            result = await self.db.execute(query)
            medicines = {m.id: m for m in result.scalars().all()}

        # Get suppliers
        query = select(Supplier).where(Supplier.is_active == True)
        result = await self.db.execute(query)
        suppliers = {s.id: s for s in result.scalars().all()}

        # Build simulation state
        state = SimulationState(
            scenario_id=scenario_id,
            scenario_config=config,
            medicines=medicines,
            suppliers=suppliers,
        )

        # Copy inventory for each hospital
        for hospital in hospitals:
            hospital_state = HospitalSimState(
                hospital_id=hospital.id,
                hospital_name=hospital.name,
                latitude=hospital.latitude or 0.0,
                longitude=hospital.longitude or 0.0,
                safety_stock=hospital.safety_stock or {},
                procurement_lead_times=hospital.procurement_lead_times or {},
            )

            # Get inventory batches
            query = select(InventoryBatch).where(
                InventoryBatch.hospital_id == hospital.id,
                InventoryBatch.deleted_at.is_(None),
                InventoryBatch.is_active == True,
            )
            if affected_medicine_ids:
                query = query.where(InventoryBatch.medicine_id.in_(affected_medicine_ids))

            result = await self.db.execute(query)
            batches = result.scalars().all()

            for batch in batches:
                sim_batch = SimBatch(
                    id=batch.id,
                    hospital_id=batch.hospital_id,
                    medicine_id=batch.medicine_id,
                    batch_number=batch.batch_number,
                    quantity_on_hand=batch.quantity_on_hand,
                    quantity_reserved=batch.quantity_reserved,
                    expiry_date=batch.expiry_date,
                    unit_cost=float(batch.unit_cost) if batch.unit_cost else None,
                )
                hospital_state.batches[batch.id] = sim_batch

            # Load consumption history for forecasting
            await self._load_consumption_history(hospital_state, affected_medicine_ids)

            state.hospitals[hospital.id] = hospital_state

            # Persist to sim_inventory table
            await self._persist_sim_inventory(scenario_id, hospital_state)

        # Update scenario status
        scenario.status = SimulationStatus.RUNNING
        scenario.started_at = datetime.utcnow()
        await self.db.flush()

        logger.info(f"Initialized simulation {scenario_id} with {len(state.hospitals)} hospitals")
        return state

    async def _load_consumption_history(
        self,
        hospital_state: HospitalSimState,
        medicine_ids: Optional[List[UUID]] = None,
        days: int = 90
    ):
        """Load consumption history for forecasting"""
        from app.models.inventory import Consumption

        end_date = date.today()
        start_date = end_date - timedelta(days=days)

        query = select(Consumption).where(
            Consumption.hospital_id == hospital_state.hospital_id,
            Consumption.consumption_date >= start_date,
            Consumption.consumption_date <= end_date,
            Consumption.deleted_at.is_(None)
        )
        if medicine_ids:
            query = query.where(Consumption.medicine_id.in_(medicine_ids))

        query = query.order_by(Consumption.consumption_date)
        result = await self.db.execute(query)
        consumptions = result.scalars().all()

        # Group by medicine
        from collections import defaultdict
        by_medicine = defaultdict(list)
        for c in consumptions:
            by_medicine[c.medicine_id].append(c.quantity)

        hospital_state.medicine_demand = dict(by_medicine)

    async def _persist_sim_inventory(self, scenario_id: UUID, hospital_state: HospitalSimState):
        """Persist initial inventory to sim_inventory table"""
        for batch in hospital_state.batches.values():
            sim_inv = SimInventory(
                simulation_id=scenario_id,
                hospital_id=hospital_state.hospital_id,
                medicine_id=batch.medicine_id,
                batch_id=batch.id,
                quantity_on_hand=batch.quantity_on_hand,
                quantity_reserved=batch.quantity_reserved,
                expiry_date=batch.expiry_date,
            )
            self.db.add(sim_inv)

    # =========================================================================
    # Simulation Execution
    # =========================================================================

    async def run_simulation(
        self,
        state: SimulationState,
        max_days: Optional[int] = None,
    ) -> SimulationResult:
        """
        Run simulation day by day.

        Args:
            state: Initialized simulation state
            max_days: Maximum days to run (default from config)

        Returns:
            SimulationResult with complete results
        """
        start_time = datetime.utcnow()
        max_days = max_days or min(state.scenario_config.duration_days, self.config["max_duration_days"])

        # Create scenario handlers
        scenario_handlers = self._create_scenario_handlers(state.scenario_config)

        # Capture initial state for comparison
        initial_state = self._capture_state_snapshot(state)

        # Run each day
        for day in range(1, max_days + 1):
            state.current_day = day
            logger.debug(f"Running simulation day {day}/{max_days}")

            # Execute daily step
            await self._run_day(state, scenario_handlers)

            # Capture snapshot
            snapshot = self._capture_daily_snapshot(state, day)
            state.daily_snapshots.append(snapshot)

            # Check for early termination (all stable)
            if self._check_stable(state):
                logger.info(f"Simulation stabilized at day {day}, stopping early")
                break

        # Generate final results
        result = self._generate_results(state, initial_state, start_time)

        # Persist results
        await self._persist_results(state.scenario_id, result)

        return result

    def _create_scenario_handlers(self, config: ScenarioConfig) -> Dict:
        """Create scenario handler instances"""
        handlers = {}
        if config.scenario_type in [ScenarioType.DEMAND_SURGE, ScenarioType.COMBINED]:
            handlers["demand"] = DemandSurgeScenario(config)
        if config.scenario_type in [ScenarioType.SUPPLY_DISRUPTION, ScenarioType.COMBINED]:
            handlers["supply"] = SupplyDisruptionScenario(config)
        if config.scenario_type in [ScenarioType.FACILITY_OUTAGE, ScenarioType.COMBINED]:
            handlers["facility"] = FacilityOutageScenario(config)
        if config.scenario_type == ScenarioType.COMBINED:
            handlers["combined"] = CombinedScenario(config)
        return handlers

    async def _run_day(
        self,
        state: SimulationState,
        scenario_handlers: Dict,
    ):
        """Execute one day of simulation"""
        day = state.current_day

        # 1. Process facility outages
        self._process_facility_outages(state, scenario_handlers)

        # 2. Calculate effective demand for each hospital-medicine
        demands = self._calculate_daily_demands(state, scenario_handlers, day)

        # 3. Consume inventory (FEFO)
        self._consume_inventory(state, demands)

        # 4. Check expiries
        if self.config["expiry_check_enabled"]:
            self._process_expiry(state)

        # 5. Process in-transit transfers
        self._process_transfer_arrivals(state)

        # 6. Process procurement arrivals
        self._process_procurement_arrivals(state)

        # 7. Run AI recommendations (stockout risk, redistribution, procurement)
        if day % self.config["recommendation_frequency_days"] == 0:
            await self._run_ai_recommendations(state, scenario_handlers)

        # 8. Auto-execute emergency transfers/procurement
        if self.config["emergency_auto_approve"]:
            self._execute_emergency_actions(state)

    def _process_facility_outages(
        self,
        state: SimulationState,
        handlers: Dict,
    ):
        """Process facility outage effects"""
        facility_handler = handlers.get("facility") or handlers.get("combined")
        if not facility_handler:
            return

        for hospital_state in state.hospitals.values():
            status = facility_handler.get_hospital_status(hospital_state.hospital_id, state.current_day)
            if status.get("is_outage"):
                if state.current_day == 1:
                    # First day of outage
                    self._add_event(state, SimulationEventType.FACILITY_OUTAGE_START, hospital_state.hospital_id, None, {
                        "outage_type": status.get("outage_type"),
                        "inventory_accessible": status.get("inventory_accessible"),
                    })
                # Mark hospital as having limited operations
                hospital_state.is_outage = True
                hospital_state.outage_status = status
            elif getattr(hospital_state, 'is_outage', False):
                # Outage ended
                self._add_event(state, SimulationEventType.FACILITY_OUTAGE_END, hospital_state.hospital_id, None, {})
                hospital_state.is_outage = False

    def _calculate_daily_demands(
        self,
        state: SimulationState,
        handlers: Dict,
        day: int,
    ) -> Dict[Tuple[UUID, UUID], float]:
        """Calculate effective demand for each hospital-medicine"""
        demands = {}

        demand_handler = handlers.get("demand") or handlers.get("combined")
        facility_handler = handlers.get("facility") or handlers.get("combined")

        for hospital_state in state.hospitals.values():
            # Skip if facility outage with no inventory access
            if getattr(hospital_state, 'is_outage', False):
                outage_status = getattr(hospital_state, 'outage_status', {})
                if not outage_status.get("inventory_accessible", True):
                    continue  # No consumption recording during outage

            for medicine_id, medicine in state.medicines.items():
                # Get base demand from history
                history = hospital_state.medicine_demand.get(medicine_id, [])
                if not history:
                    continue

                # Calculate average daily demand (smoothed)
                recent = history[-self.config["consumption_smoothing_days"]:]
                base_demand = sum(recent) / len(recent) if recent else 0

                if base_demand <= 0:
                    continue

                # Apply demand surge
                multiplier = 1.0
                if demand_handler:
                    if hasattr(demand_handler, 'get_combined_demand_multiplier'):
                        # Combined scenario
                        hosp_categories = [medicine.category] if medicine.category else []
                        multiplier = demand_handler.get_combined_demand_multiplier(
                            day, hospital_state.hospital_id, medicine_id, hosp_categories
                        )
                    elif hasattr(demand_handler, 'is_affected'):
                        # Demand surge scenario
                        hosp_categories = [medicine.category] if medicine.category else []
                        if demand_handler.is_affected(hospital_state.hospital_id, medicine_id, hosp_categories):
                            multiplier = demand_handler.get_multiplier(day)

                # Apply patient transfer demand (facility outage)
                transfer_demand = 0.0
                if facility_handler and hasattr(facility_handler, 'get_patient_transfer_demand'):
                    transfer_demand = facility_handler.get_patient_transfer_demand(hospital_state.hospital_id, day)

                effective_demand = base_demand * multiplier + transfer_demand * base_demand
                demands[(hospital_state.hospital_id, medicine_id)] = effective_demand

        return demands

    def _consume_inventory(
        self,
        state: SimulationState,
        demands: Dict[Tuple[UUID, UUID], float],
    ):
        """Consume inventory using FEFO"""
        for (hospital_id, medicine_id), demand in demands.items():
            hospital_state = state.hospitals.get(hospital_id)
            if not hospital_state:
                continue

            # Get batches for this medicine (FEFO order)
            batches = [
                b for b in hospital_state.batches.values()
                if b.medicine_id == medicine_id and b.available_quantity > 0
            ]
            batches.sort(key=lambda b: b.expiry_date)  # FEFO

            remaining = demand
            consumed_batches = []

            for batch in batches:
                if remaining <= 0:
                    break

                available = batch.available_quantity
                take = min(available, remaining)

                # Update batch
                batch.quantity_on_hand -= take
                remaining -= take

                consumed_batches.append({
                    "batch_id": str(batch.id),
                    "batch_number": batch.batch_number,
                    "quantity": take,
                    "expiry_date": batch.expiry_date.isoformat(),
                })

            # Record consumption
            fulfilled = demand - remaining
            hospital_state.daily_consumption[(medicine_id, state.current_day)] = fulfilled

            if remaining > 0:
                # Stockout!
                self._add_event(state, SimulationEventType.STOCKOUT, hospital_id, medicine_id, {
                    "demanded": demand,
                    "fulfilled": fulfilled,
                    "shortfall": remaining,
                    "batches_consumed": consumed_batches,
                })
                hospital_state.stockout_events.append(state.events[-1])

    def _process_expiry(self, state: SimulationState):
        """Process batch expiries"""
        current_date = date.today() + timedelta(days=state.current_day)

        for hospital_state in state.hospitals.values():
            expired_batches = []
            for batch_id, batch in list(hospital_state.batches.items()):
                if batch.expiry_date <= current_date:
                    # Batch expired
                    waste_qty = batch.quantity_on_hand
                    hospital_state.waste_from_expiry += waste_qty
                    expired_batches.append({
                        "batch_id": str(batch_id),
                        "batch_number": batch.batch_number,
                        "quantity_wasted": waste_qty,
                        "expiry_date": batch.expiry_date.isoformat(),
                    })
                    del hospital_state.batches[batch_id]

            if expired_batches:
                self._add_event(state, SimulationEventType.EXPIRY, hospital_state.hospital_id, None, {
                    "expired_batches": expired_batches,
                    "total_wasted": sum(b["quantity_wasted"] for b in expired_batches),
                })

    def _process_transfer_arrivals(self, state: SimulationState):
        """Process arriving transfers"""
        arrived = []
        for transfer in state.active_transfers:
            arrival_day = transfer.get("arrival_day", 0)
            if state.current_day >= arrival_day:
                # Transfer arrived
                hospital_state = state.hospitals.get(transfer["to_hospital_id"])
                if hospital_state:
                    # Add to inventory (create or update batch)
                    # Simplified: just add to first matching batch or create virtual
                    med_batches = [b for b in hospital_state.batches.values() if b.medicine_id == transfer["medicine_id"]]
                    if med_batches:
                        med_batches[0].quantity_on_hand += transfer["quantity"]
                    else:
                        # Create virtual batch
                        pass

                    hospital_state.transfers_received.append(transfer)
                    self._add_event(state, SimulationEventType.TRANSFER_EXECUTED,
                        transfer["to_hospital_id"], transfer["medicine_id"], transfer)
                arrived.append(transfer)

        # Remove arrived transfers
        state.active_transfers = [t for t in state.active_transfers if t not in arrived]

    def _process_procurement_arrivals(self, state: SimulationState):
        """Process arriving procurement orders"""
        arrived = []
        for order in state.hospitals.values():
            # This would track procurement orders per hospital
            pass

    async def _run_ai_recommendations(
        self,
        state: SimulationState,
        handlers: Dict,
    ):
        """Run AI recommendations for redistribution and procurement"""
        # This would integrate with the actual AI services
        # For simulation, we use simplified logic

        # Check stockout risks and propose transfers
        self._propose_emergency_transfers(state)

        # Check procurement needs
        self._propose_emergency_procurement(state)

    def _propose_emergency_transfers(self, state: SimulationState):
        """Propose emergency transfers for stockouts"""
        # Find hospitals with stockouts
        for hospital_state in state.hospitals.values():
            for medicine_id in state.medicines:
                # Get current available stock
                med_batches = [b for b in hospital_state.batches.values() if b.medicine_id == medicine_id]
                available = sum(b.available_quantity for b in med_batches)

                if available <= 0:
                    # Find donors
                    donors = self._find_donors(state, medicine_id, hospital_state.hospital_id)
                    for donor_state in donors:
                        donor_batches = [b for b in donor_state.batches.values() if b.medicine_id == medicine_id]
                        donor_available = sum(b.available_quantity for b in donor_batches)

                        # Calculate donor protected requirement
                        safety = donor_state.safety_stock.get(str(medicine_id), 0)
                        lead_time = donor_state.procurement_lead_times.get(str(medicine_id), 7)
                        donor_demand = self._get_avg_demand(donor_state, medicine_id)
                        protected = safety + int(donor_demand * lead_time)

                        transferable = donor_available - protected
                        if transferable > 0:
                            # Propose transfer
                            qty = min(transferable, int(donor_demand * 14))  # 2 weeks supply
                            transfer = {
                                "from_hospital_id": donor_state.hospital_id,
                                "to_hospital_id": hospital_state.hospital_id,
                                "medicine_id": medicine_id,
                                "quantity": qty,
                                "priority": "EMERGENCY",
                                "arrival_day": state.current_day + 1,  # Simplified: 1 day transport
                                "proposed_day": state.current_day,
                            }
                            state.active_transfers.append(transfer)
                            donor_state.transfers_sent.append(transfer)
                            self._add_event(state, SimulationEventType.TRANSFER_PROPOSED,
                                donor_state.hospital_id, medicine_id, transfer)
                            break  # One donor per shortage for simplicity

    def _propose_emergency_procurement(self, state: SimulationState):
        """Propose emergency procurement for unmet needs"""
        for hospital_state in state.hospitals.values():
            for medicine_id in state.medicines:
                med_batches = [b for b in hospital_state.batches.values() if b.medicine_id == medicine_id]
                available = sum(b.available_quantity for b in med_batches)

                # Check if there are pending transfers
                incoming = sum(
                    t["quantity"] for t in state.active_transfers
                    if t["to_hospital_id"] == hospital_state.hospital_id and t["medicine_id"] == medicine_id
                )

                total_available = available + incoming

                # Calculate need
                safety = hospital_state.safety_stock.get(str(medicine_id), 0)
                lead_time = hospital_state.procurement_lead_times.get(str(medicine_id), 7)
                avg_demand = self._get_avg_demand(hospital_state, medicine_id)
                need = int(avg_demand * lead_time) + safety - total_available

                if need > 0:
                    # Find supplier
                    supplier = self._find_supplier(state, medicine_id)
                    if supplier:
                        order = {
                            "hospital_id": hospital_state.hospital_id,
                            "medicine_id": medicine_id,
                            "supplier_id": supplier.id,
                            "quantity": need,
                            "unit_cost": 10.0,  # Simplified
                            "total_cost": need * 10.0,
                            "expected_arrival_day": state.current_day + lead_time,
                            "ordered_day": state.current_day,
                            "priority": "EMERGENCY",
                        }
                        hospital_state.procurement_orders.append(order)
                        self._add_event(state, SimulationEventType.PROCUREMENT_ORDERED,
                            hospital_state.hospital_id, medicine_id, order)

    def _execute_emergency_actions(self, state: SimulationState):
        """Auto-approve and execute emergency actions"""
        # In simulation, proposed transfers and procurement are auto-executed
        # The _propose methods already add to active_transfers and procurement_orders
        pass

    def _find_donors(self, state: SimulationState, medicine_id: UUID, exclude_hospital: UUID) -> List[HospitalSimState]:
        """Find potential donor hospitals"""
        donors = []
        for h_state in state.hospitals.values():
            if h_state.hospital_id == exclude_hospital:
                continue
            if getattr(h_state, 'is_outage', False):
                continue
            # Check if has medicine
            med_batches = [b for b in h_state.batches.values() if b.medicine_id == medicine_id]
            if med_batches:
                donors.append(h_state)
        return donors

    def _find_supplier(self, state: SimulationState, medicine_id: UUID) -> Optional[Supplier]:
        """Find supplier for medicine"""
        for supplier in state.suppliers.values():
            if supplier.is_preferred:
                return supplier
        return list(state.suppliers.values())[0] if state.suppliers else None

    def _get_avg_demand(self, hospital_state: HospitalSimState, medicine_id: UUID) -> float:
        """Get average daily demand"""
        history = hospital_state.medicine_demand.get(medicine_id, [])
        if not history:
            return 0.0
        recent = history[-self.config["consumption_smoothing_days"]:]
        return sum(recent) / len(recent)

    def _add_event(self, state: SimulationState, event_type: SimulationEventType,
                   hospital_id: UUID, medicine_id: UUID, details: Dict):
        """Add event to simulation log"""
        event = SimulationEvent(
            day=state.current_day,
            event_type=event_type,
            hospital_id=hospital_id,
            medicine_id=medicine_id,
            details=details,
        )
        state.events.append(event)

    # =========================================================================
    # Result Generation
    # =========================================================================

    def _capture_state_snapshot(self, state: SimulationState) -> Dict:
        """Capture initial state for comparison"""
        snapshot = {}
        for h_id, h_state in state.hospitals.items():
            snapshot[str(h_id)] = {}
            for m_id in state.medicines:
                batches = [b for b in h_state.batches.values() if b.medicine_id == m_id]
                total = sum(b.quantity_on_hand for b in batches)
                available = sum(b.available_quantity for b in batches)
                snapshot[str(h_id)][str(m_id)] = {
                    "total": total,
                    "available": available,
                }
        return snapshot

    def _capture_daily_snapshot(self, state: SimulationState, day: int) -> DailySnapshot:
        """Capture daily snapshot for charts"""
        total_stock = 0
        total_shortages = 0
        hospitals_at_risk = 0

        for h_state in state.hospitals.values():
            for m_id in state.medicines:
                batches = [b for b in h_state.batches.values() if b.medicine_id == m_id]
                available = sum(b.available_quantity for b in batches)
                total_stock += available

                if available <= 0:
                    total_shortages += 1

            # Check if hospital at risk
            if any(len([b for b in h_state.batches.values() if b.medicine_id == m_id and b.available_quantity <= 0]) > 0 for m_id in state.medicines):
                hospitals_at_risk += 1

        return DailySnapshot(
            day=day,
            date=date.today() + timedelta(days=day),
            total_network_stock=total_stock,
            total_shortages=total_shortages,
            hospitals_at_risk=hospitals_at_risk,
            transfers_in_transit=len(state.active_transfers),
            procurement_pending=sum(len(h.procurement_orders) for h in state.hospitals.values()),
        )

    def _check_stable(self, state: SimulationState) -> bool:
        """Check if simulation has stabilized (no changes for several days)"""
        if len(state.daily_snapshots) < 7:
            return False

        # Check last 7 days for no stockouts, no new transfers, no new procurement
        recent = state.daily_snapshots[-7:]
        stockouts_stable = all(s.total_shortages == recent[0].total_shortages for s in recent)
        transfers_stable = all(s.transfers_in_transit == recent[0].transfers_in_transit for s in recent)
        procurement_stable = all(s.procurement_pending == recent[0].procurement_pending for s in recent)

        return stockouts_stable and transfers_stable and procurement_stable

    def _generate_results(
        self,
        state: SimulationState,
        initial_state: Dict,
        start_time: datetime,
    ) -> SimulationResult:
        """Generate complete simulation results"""
        duration = (datetime.utcnow() - start_time).total_seconds()

        # Hospital results
        hospital_results = []
        for h_state in state.hospitals.values():
            med_details = []
            peak_shortage = 0
            days_short = 0

            for m_id, medicine in state.medicines.items():
                batches = [b for b in h_state.batches.values() if b.medicine_id == m_id]
                initial = initial_state.get(str(h_state.hospital_id), {}).get(str(m_id), {}).get("available", 0)
                final = sum(b.available_quantity for b in batches)

                # Calculate shortage days
                shortage_days = 0
                for day in range(1, state.current_day + 1):
                    # Would need daily tracking - simplified
                    pass

                if initial > final:
                    peak_shortage = max(peak_shortage, initial - final)

                med_details.append({
                    "medicine_id": str(m_id),
                    "medicine_name": f"{medicine.generic_name} {medicine.strength} {medicine.form}",
                    "initial_stock": initial,
                    "final_stock": final,
                    "change": final - initial,
                })

            hospital_results.append(HospitalSimulationResult(
                hospital_id=h_state.hospital_id,
                hospital_name=h_state.hospital_name,
                initial_total_stock=sum(
                    initial_state.get(str(h_state.hospital_id), {}).get(str(m_id), {}).get("available", 0)
                    for m_id in state.medicines
                ),
                final_total_stock=sum(
                    sum(b.available_quantity for b in h_state.batches.values() if b.medicine_id == m_id)
                    for m_id in state.medicines
                ),
                peak_shortage_units=peak_shortage,
                days_with_shortage=days_short,
                stockout_events=len(h_state.stockout_events),
                transfers_received=len(h_state.transfers_received),
                transfers_sent=len(h_state.transfers_sent),
                procurement_received=0,  # Simplified
                waste_from_expiry=h_state.waste_from_expiry,
                cost_impact=0.0,  # Would calculate
                medicine_details=med_details,
            ))

        # Medicine results
        medicine_results = []
        for m_id, medicine in state.medicines.items():
            hospitals_affected = 0
            total_initial = 0
            total_final = 0
            network_peak_shortage = 0
            network_days_short = 0
            transfers_executed = 0
            procurement_executed = 0

            for h_state in state.hospitals.values():
                initial = initial_state.get(str(h_state.hospital_id), {}).get(str(m_id), {}).get("available", 0)
                final = sum(b.available_quantity for b in h_state.batches.values() if b.medicine_id == m_id)
                if initial != final or initial > 0:
                    hospitals_affected += 1
                total_initial += initial
                total_final += final
                if initial > final:
                    network_peak_shortage = max(network_peak_shortage, initial - final)

            medicine_results.append(MedicineSimulationResult(
                medicine_id=m_id,
                medicine_name=f"{medicine.generic_name} {medicine.strength} {medicine.form}",
                hospitals_affected=hospitals_affected,
                total_initial_stock=total_initial,
                total_final_stock=total_final,
                network_shortage_peak=network_peak_shortage,
                network_days_short=network_days_short,
                transfers_executed=transfers_executed,
                procurement_executed=procurement_executed,
                criticality=medicine.category or "MEDIUM",
            ))

        # Transfer network
        all_transfers = []
        for h_state in state.hospitals.values():
            all_transfers.extend(h_state.transfers_sent)

        transfer_network = TransferNetworkResult(
            total_proposed=len(all_transfers),
            total_executed=len([t for t in all_transfers if t.get("arrival_day", 999) <= state.current_day]),
            total_quantity=sum(t["quantity"] for t in all_transfers),
            avg_transport_hours=24.0,  # Simplified
            completion_rate=1.0 if all_transfers else 0.0,
            donor_utilization={},
            recipient_coverage={},
        )

        # Procurement
        all_orders = []
        for h_state in state.hospitals.values():
            all_orders.extend(h_state.procurement_orders)

        procurement_plan = ProcurementResult(
            total_orders=len(all_orders),
            total_quantity=sum(o["quantity"] for o in all_orders),
            total_cost=sum(o["total_cost"] for o in all_orders),
            by_supplier={},
            by_urgency={"EMERGENCY": len([o for o in all_orders if o.get("priority") == "EMERGENCY"])},
        )

        # Key findings and action items
        key_findings = self._generate_key_findings(state, hospital_results, medicine_results)
        action_items = self._generate_action_items(state, hospital_results)

        return SimulationResult(
            scenario_id=state.scenario_id,
            scenario_name=state.scenario_config.name,
            status="COMPLETED",
            duration_seconds=duration,
            total_hospitals=len(state.hospitals),
            medicines_affected=sum(1 for m in medicine_results if m.hospitals_affected > 0),
            projected_stockouts=sum(h.stockout_events for h in hospital_results),
            critical_gaps=sum(1 for h in hospital_results if h.peak_shortage_units > 100),
            recommended_transfers=transfer_network.total_proposed,
            emergency_procurement_needed=procurement_plan.total_orders,
            estimated_cost=procurement_plan.total_cost,
            hospital_results=hospital_results,
            medicine_results=medicine_results,
            transfer_network=transfer_network,
            procurement_plan=procurement_plan,
            daily_snapshots=state.daily_snapshots,
            key_findings=key_findings,
            action_items=action_items,
            started_at=start_time,
            completed_at=datetime.utcnow(),
        )

    def _generate_key_findings(
        self,
        state: SimulationState,
        hospital_results: List[HospitalSimulationResult],
        medicine_results: List[MedicineSimulationResult],
    ) -> List[str]:
        """Generate key findings from simulation"""
        findings = []

        # Total stockouts
        total_stockouts = sum(h.stockout_events for h in hospital_results)
        if total_stockouts > 0:
            findings.append(f"{total_stockouts} stockout events occurred across {sum(1 for h in hospital_results if h.stockout_events > 0)} hospitals")

        # Critical gaps
        critical = sum(1 for h in hospital_results if h.peak_shortage_units > 100)
        if critical > 0:
            findings.append(f"{critical} hospitals face critical shortages (>100 units peak)")

        # Transfer effectiveness
        if state.active_transfers:
            findings.append(f"Transfer network proposed {len(state.active_transfers)} emergency transfers")

        # Expiry waste
        total_waste = sum(h.waste_from_expiry for h in hospital_results)
        if total_waste > 0:
            findings.append(f"{total_waste} units wasted due to expiry during simulation")

        # Procurement needs
        total_orders = sum(len(h.procurement_orders) for h in hospital_results.values())
        if total_orders > 0:
            findings.append(f"{total_orders} emergency procurement orders needed")

        return findings

    def _generate_action_items(
        self,
        state: SimulationState,
        hospital_results: List[HospitalSimulationResult],
    ) -> List[ActionItem]:
        """Generate actionable recommendations"""
        items = []

        for h_result in hospital_results:
            if h_result.stockout_events > 0:
                items.append(ActionItem(
                    priority="CRITICAL",
                    category="TRANSFER",
                    description=f"{h_result.hospital_name} experienced {h_result.stockout_events} stockouts. Immediate redistribution required.",
                    hospital_id=h_result.hospital_id,
                ))

            if h_result.peak_shortage_units > 50:
                items.append(ActionItem(
                    priority="HIGH",
                    category="PROCUREMENT",
                    description=f"{h_result.hospital_name} peak shortage: {h_result.peak_shortage_units} units. Emergency procurement recommended.",
                    hospital_id=h_result.hospital_id,
                ))

        return items

    async def _persist_results(self, scenario_id: UUID, result: SimulationResult):
        """Persist results to database"""
        scenario = await self.db.get(Simulation, scenario_id)
        if scenario:
            scenario.status = SimulationStatus.COMPLETED
            scenario.completed_at = datetime.utcnow()
            scenario.duration_seconds = result.duration_seconds
            scenario.results = {
                "summary": {
                    "total_hospitals": result.total_hospitals,
                    "medicines_affected": result.medicines_affected,
                    "projected_stockouts": result.projected_stockouts,
                    "critical_gaps": result.critical_gaps,
                    "recommended_transfers": result.recommended_transfers,
                    "emergency_procurement_needed": result.emergency_procurement_needed,
                    "estimated_cost": result.estimated_cost,
                },
                "hospital_results": [
                    {
                        "hospital_id": str(r.hospital_id),
                        "hospital_name": r.hospital_name,
                        "initial_total_stock": r.initial_total_stock,
                        "final_total_stock": r.final_total_stock,
                        "peak_shortage_units": r.peak_shortage_units,
                        "days_with_shortage": r.days_with_shortage,
                        "stockout_events": r.stockout_events,
                        "transfers_received": r.transfers_received,
                        "transfers_sent": r.transfers_sent,
                        "waste_from_expiry": r.waste_from_expiry,
                        "medicine_details": r.medicine_details,
                    }
                    for r in result.hospital_results
                ],
                "key_findings": result.key_findings,
                "action_items": [
                    {
                        "priority": a.priority,
                        "category": a.category,
                        "description": a.description,
                        "hospital_id": str(a.hospital_id) if a.hospital_id else None,
                        "estimated_cost": a.estimated_cost,
                    }
                    for a in result.action_items
                ],
            }
            await self.db.flush()

    # =========================================================================
    # Reset
    # =========================================================================

    async def reset_simulation(self, scenario_id: UUID) -> SimulationState:
        """Reset simulation to initial state"""
        # Delete all sim_inventory records
        query = select(SimInventory).where(SimInventory.simulation_id == scenario_id)
        result = await self.db.execute(query)
        for inv in result.scalars().all():
            await self.db.delete(inv)

        # Reset scenario status
        scenario = await self.db.get(Simulation, scenario_id)
        if scenario:
            scenario.status = SimulationStatus.CREATED
            scenario.started_at = None
            scenario.completed_at = None
            scenario.duration_seconds = None
            scenario.results = None
            scenario.error_message = None
            await self.db.flush()

        # Re-initialize
        return await self.initialize_simulation(scenario_id)


class SimulationEngine:
    """High-level simulation engine interface"""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.runner = SimulationRunner(db)

    async def create_and_run(
        self,
        config: ScenarioConfig,
        created_by: Optional[UUID] = None,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """Create scenario, initialize, and run simulation"""
        # Create scenario record
        scenario = Simulation(
            name=config.name,
            description=config.description,
            scenario_type=config.scenario_type,
            config=config.to_dict(),
            status=SimulationStatus.CREATED,
            created_by=created_by,
        )
        self.db.add(scenario)
        await self.db.flush()

        # Initialize
        state = await self.runner.initialize_simulation(
            scenario.id,
            affected_hospital_ids,
            affected_medicine_ids,
        )

        # Run
        result = await self.runner.run_simulation(state)

        return result

    async def run_existing(
        self,
        scenario_id: UUID,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """Run existing scenario"""
        state = await self.runner.initialize_simulation(
            scenario_id,
            affected_hospital_ids,
            affected_medicine_ids,
        )
        return await self.runner.run_simulation(state)

    async def reset_and_rerun(
        self,
        scenario_id: UUID,
        affected_hospital_ids: Optional[List[UUID]] = None,
        affected_medicine_ids: Optional[List[UUID]] = None,
    ) -> SimulationResult:
        """Reset and re-run scenario"""
        await self.runner.reset_simulation(scenario_id)
        return await self.run_existing(scenario_id, affected_hospital_ids, affected_medicine_ids)

    async def get_results(self, scenario_id: UUID) -> Optional[SimulationResult]:
        """Get results for completed scenario"""
        scenario = await self.db.get(Simulation, scenario_id)
        if not scenario or not scenario.results:
            return None

        # Reconstruct SimulationResult from stored data
        # Simplified - would need full deserialization
        return None