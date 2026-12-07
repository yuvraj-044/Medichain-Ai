# MediChain AI - Emergency Simulation Engine

## Overview
The Emergency Scenario Simulator allows users to model crisis situations (demand surges, supply disruptions, facility outages) and evaluate the resilience of the medicine supply network. Simulations run on isolated data copies to avoid affecting production/demo data.

## Simulation Architecture

### Isolation Strategy
- **Separate Tables**: `simulations`, `sim_inventory` (isolated from `inventory_batches`)
- **Copy-on-Write**: Initial state copied from production at scenario start
- **No Side Effects**: Production inventory never modified by simulations
- **Configurable Cleanup**: Auto-delete after configurable TTL (default 24 hours)

### State Management
```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   CREATED       │────▶│    RUNNING       │────▶│   COMPLETED     │
│  (config set)   │     │  (processing)    │     │  (results ready)│
└─────────────────┘     └──────────────────┘     └─────────────────┘
                              │                        │
                              ▼                        ▼
                        ┌─────────────┐          ┌─────────────┐
                        │   FAILED    │          │  CANCELLED  │
                        │  (error)    │          │ (user stop) │
                        └─────────────┘          └─────────────┘
```

## Scenario Types

### 1. Demand Surge (Pandemic, Seasonal, Disaster)
```json
{
  "type": "DEMAND_SURGE",
  "parameters": {
    "demand_multiplier": 3.0,           // 3x normal demand
    "duration_days": 30,
    "ramp_up_days": 3,                  // Gradual increase
    "ramp_down_days": 7,                // Gradual decrease
    "affected_hospitals": ["ALL"] | ["uuid1", "uuid2"],
    "affected_medicine_categories": ["ANTIVIRAL", "RESPIRATORY", "ANTIBIOTIC"] | ["ALL"],
    "affected_medicine_ids": ["uuid1"] | [],
    "geographic_scope": "NETWORK" | "REGION" | "HOSPITAL"
  }
}
```

**Simulation Logic:**
- Day 1-3: Demand ramps from 1x to 3x (linear)
- Day 4-24: Sustained 3x demand
- Day 25-30: Demand ramps down from 3x to 1x
- Consumption drawn from inventory daily
- Stockout when inventory ≤ 0
- Auto-trigger transfers when risk > threshold
- Auto-trigger emergency procurement when transfers insufficient

### 2. Supply Disruption (Supplier Failure, Transport Blockage)
```json
{
  "type": "SUPPLY_DISRUPTION",
  "parameters": {
    "supplier_ids": ["uuid1", "uuid2"],
    "disruption_days": 14,
    "affected_medicines": ["uuid1", "uuid2"] | "ALL_FROM_SUPPLIER",
    "disruption_type": "COMPLETE" | "PARTIAL",
    "partial_reduction": 0.5,  // 50% supply if PARTIAL
    "alternative_suppliers": ["uuid3"],  // Auto-switch if configured
    "lead_time_increase_days": 7
  }
}
```

**Simulation Logic:**
- Procurement orders to affected suppliers delayed/blocked
- Alternative suppliers used if available (with lead time penalty)
- Inventory depletion accelerated due to no replenishment
- Transfer network becomes critical supply source

### 3. Facility Outage (Power, Flood, Evacuation)
```json
{
  "type": "FACILITY_OUTAGE",
  "parameters": {
    "hospital_ids": ["uuid1"],
    "outage_days": 7,
    "outage_type": "FULL" | "PARTIAL",
    "affected_departments": ["ICU", "ER"] | "ALL",
    "inventory_accessible": false,  // Can't dispatch/receive
    "patient_transfer": true,       // Patients moved to other hospitals
    "receiving_hospitals": ["uuid2", "uuid3"]
  }
}
```

**Simulation Logic:**
- Affected hospital: No consumption recording, no transfers in/out
- If `patient_transfer`: Receiving hospitals get additional demand
- Inventory at affected hospital frozen (but expiry continues)
- Network must cover additional demand at receiving hospitals

### 4. Combined Scenario
```json
{
  "type": "COMBINED",
  "parameters": {
    "sub_scenarios": [
      { "type": "DEMAND_SURGE", "parameters": {...}, "weight": 1.0 },
      { "type": "SUPPLY_DISRUPTION", "parameters": {...}, "weight": 0.5 }
    ],
    "interaction_model": "ADDITIVE" | "MULTIPLICATIVE"
  }
}
```

## Simulation Engine

### Initialization
```python
def initialize_simulation(scenario_id: UUID) -> SimulationState:
    """Copy production state to simulation tables."""
    scenario = get_scenario(scenario_id)
    
    # Copy inventory for affected hospitals
    hospitals = get_affected_hospitals(scenario)
    for hospital in hospitals:
        batches = get_inventory_batches(hospital.id)
        for batch in batches:
            create_sim_inventory(
                simulation_id=scenario_id,
                hospital_id=hospital.id,
                medicine_id=batch.medicine_id,
                batch_id=batch.id,
                quantity_on_hand=batch.quantity_on_hand,
                quantity_reserved=batch.quantity_reserved
            )
    
    # Copy consumption patterns (for forecasting)
    consumption_history = get_consumption_history(hospitals, days=90)
    store_sim_consumption_history(scenario_id, consumption_history)
    
    # Initialize simulation state
    return SimulationState(
        scenario_id=scenario_id,
        current_day=0,
        inventory=load_sim_inventory(scenario_id),
        consumption_history=consumption_history,
        active_transfers=[],
        procurement_orders=[],
        events=[]
    )
```

### Daily Simulation Step
```python
def run_simulation_day(state: SimulationState, scenario: Scenario) -> SimulationState:
    """Execute one day of simulation."""
    state.current_day += 1
    daily_events = []
    
    # 1. Calculate effective demand for each hospital-medicine
    for hospital in state.hospitals:
        for medicine in state.medicines:
            base_demand = get_average_daily_demand(hospital.id, medicine.id)
            effective_demand = calculate_effective_demand(
                base_demand, scenario, state.current_day, hospital.id, medicine.id
            )
            
            # 2. Consume from inventory (FEFO)
            consumption = consume_inventory_fefo(
                state.inventory[hospital.id][medicine.id],
                effective_demand
            )
            
            # 3. Record consumption
            record_sim_consumption(hospital.id, medicine.id, consumption)
            
            # 4. Check stockout
            if get_available_stock(state.inventory, hospital.id, medicine.id) <= 0:
                daily_events.append(StockoutEvent(hospital.id, medicine.id, state.current_day))
                # Trigger emergency response
                trigger_emergency_response(state, hospital.id, medicine.id)
    
    # 5. Process in-transit transfers
    process_transfer_arrivals(state)
    
    # 6. Process procurement arrivals
    process_procurement_arrivals(state)
    
    # 7. Run AI recommendations for next day
    if state.current_day % RECOMMENDATION_FREQUENCY == 0:
        run_ai_recommendations(state)
    
    # 8. Expiry processing
    process_expiry(state)
    
    state.events.extend(daily_events)
    return state
```

### Demand Calculation
```python
def calculate_effective_demand(
    base_demand: float,
    scenario: Scenario,
    day: int,
    hospital_id: UUID,
    medicine_id: UUID
) -> float:
    """Calculate demand with all scenario effects."""
    demand = base_demand
    
    # Demand surge multiplier
    if scenario.type in ["DEMAND_SURGE", "COMBINED"]:
        surge_config = get_surge_config(scenario)
        if is_affected(surge_config, hospital_id, medicine_id):
            multiplier = get_surge_multiplier(surge_config, day)
            demand *= multiplier
    
    # Patient transfer in (facility outage)
    if scenario.type in ["FACILITY_OUTAGE", "COMBINED"]:
        transfer_in = get_patient_transfer_in(scenario, hospital_id, day)
        demand += transfer_in
    
    # Seasonal adjustments (baseline)
    seasonal_factor = get_seasonal_factor(medicine_id, day)
    demand *= seasonal_factor
    
    return max(0, demand)
```

### Inventory Consumption (FEFO)
```python
def consume_inventory_fefo(batches: List[SimBatch], demand: float) -> ConsumptionResult:
    """Consume from batches in First-Expired-First-Out order."""
    batches = sorted(batches, key=lambda b: b.expiry_date)
    remaining = demand
    consumed = []
    
    for batch in batches:
        available = batch.quantity_on_hand - batch.quantity_reserved
        if available <= 0:
            continue
        
        take = min(available, remaining)
        batch.quantity_on_hand -= take
        consumed.append({"batch_id": batch.id, "quantity": take})
        remaining -= take
        
        if remaining <= 0:
            break
    
    return ConsumptionResult(
        demanded=demand,
        fulfilled=demand - remaining,
        shortfall=remaining,
        batches_consumed=consumed
    )
```

### Emergency Response Triggers
```python
def trigger_emergency_response(state: SimulationState, hospital_id: UUID, medicine_id: UUID):
    """Auto-trigger transfers and procurement when stockout occurs."""
    # 1. Find donors with surplus
    donors = find_simulation_donors(state, medicine_id, exclude=hospital_id)
    
    # 2. Create transfer proposals
    for donor in donors:
        if donor.transferable_qty > 0:
            proposal = create_sim_transfer(
                from_hospital=donor.hospital_id,
                to_hospital=hospital_id,
                medicine_id=medicine_id,
                qty=min(donor.transferable_qty, calculate_need(state, hospital_id, medicine_id)),
                priority="EMERGENCY",
                auto_approve=True  # Emergency auto-approval
            )
            state.active_transfers.append(proposal)
    
    # 3. If transfers insufficient, emergency procurement
    total_incoming = sum(t.qty for t in state.active_transfers if t.to_hospital == hospital_id)
    need = calculate_need(state, hospital_id, medicine_id)
    if total_incoming < need:
        create_emergency_procurement(state, hospital_id, medicine_id, need - total_incoming)
```

## Expected Outcomes & Metrics

### Simulation Results Schema
```python
@dataclass
class SimulationResult:
    scenario_id: UUID
    status: str  # COMPLETED/FAILED
    duration_seconds: float
    
    # Network-level summary
    total_hospitals: int
    medicines_affected: int
    projected_stockouts: int
    critical_gaps: int
    recommended_transfers: int
    emergency_procurement_orders: int
    estimated_cost: float
    
    # Per-hospital results
    hospital_results: List[HospitalSimulationResult]
    
    # Per-medicine results
    medicine_results: List[MedicineSimulationResult]
    
    # Transfer network
    transfer_network: TransferNetworkResult
    
    # Procurement
    procurement_plan: ProcurementResult
    
    # Timeline
    daily_snapshots: List[DailySnapshot]  # For charts
    
    # Recommendations
    key_findings: List[str]
    action_items: List[ActionItem]
```

### Hospital Simulation Result
```python
@dataclass
class HospitalSimulationResult:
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
    medicine_details: List[MedicineDetail]
```

### Medicine Simulation Result
```python
@dataclass
class MedicineSimulationResult:
    medicine_id: UUID
    medicine_name: str
    hospitals_affected: int
    total_initial_stock: int
    total_final_stock: int
    network_shortage_peak: int
    network_days_short: int
    transfers_executed: int
    procurement_executed: int
    criticality: str  # CRITICAL/HIGH/MEDIUM/LOW
```

### Transfer Network Result
```python
@dataclass
class TransferNetworkResult:
    total_proposed: int
    total_executed: int
    total_quantity: int
    avg_transport_hours: float
    completion_rate: float
    donor_utilization: Dict[UUID, float]  # hospital_id -> % of surplus used
    recipient_coverage: Dict[UUID, float]  # hospital_id -> % of need met
```

## Example: From Requirements

### Initial State
**Hospital A:**
- Medicine X stock = 10
- Daily demand = 5
- Safety stock = 10
- Procurement lead time = 7 days

**Hospital B:**
- Medicine X stock = 100
- Daily demand = 4
- Safety stock = 20
- Reserved stock = 0
- Planning horizon = 5 days

**Transportation time = 1 day**

### Calculations

**Hospital A Required Transfer:**
```
Lead time demand = 5 × 7 = 35
Safety stock = 10
Current stock = 10
Required = 35 + 10 - 10 = 35 units
```

**Hospital B Potential Transferable:**
```
Current stock = 100
Reserved = 0
Planning horizon demand = 4 × 5 = 20
Safety stock = 20
Transferable = 100 - 0 - 20 - 20 = 60 units
```

**Recommended Transfer:**
```
MIN(35, 60) = 35 units
```

### Simulation Execution

**Day 0 (Initial):**
- Hospital A: 10 units
- Hospital B: 100 units
- Transfer proposed: 35 units from B to A

**Day 1 (Dispatch):**
- Hospital A consumes 5 units → 5 remaining
- Hospital B dispatches 35 units → 65 remaining
- Transfer in transit (1 day)

**Day 2 (Delivery):**
- Hospital A consumes 5 units → 0 remaining (stockout!)
- Transfer arrives: +35 units → 35 units
- Hospital B: 65 units

**Day 3-7:**
- Hospital A: 35 - (5 × 5) = 10 units (arrives at safety stock)
- Hospital B: 65 - (4 × 5) = 45 units (above safety stock)

**Day 8 (Procurement arrives at A):**
- Hospital A receives procurement
- Back to normal operations

### Expected Simulation Output
```json
{
  "scenario": "Emergency transfer for Medicine X",
  "hospital_a": {
    "initial_stock": 10,
    "final_stock": 35,
    "min_stock": 0,
    "stockout_days": 1,
    "transfers_received": 35,
    "consumption_during_transit": 5
  },
  "hospital_b": {
    "initial_stock": 100,
    "final_stock": 65,
    "min_stock": 65,
    "transfers_sent": 35
  },
  "transfer": {
    "proposed_qty": 35,
    "executed_qty": 35,
    "transport_days": 1,
    "validation_passed": true
  },
  "validation_checks": [
    "✓ No expired medicine transferred",
    "✓ No reserved stock transferred",
    "✓ Donor protected stock maintained (65 ≥ 40)",
    "✓ Transport feasible (1 day ≤ 72 hours)",
    "✓ Storage compatible",
    "✓ Batch expiry valid (>60 days)",
    "✓ Administrator approval required (simulated)"
  ]
}
```

## Reset Behavior

### Manual Reset
```python
def reset_simulation(scenario_id: UUID) -> void:
    """Reset simulation to initial state."""
    # Delete all sim_inventory records
    delete_sim_inventory(scenario_id)
    
    # Delete all simulation events/transfers/procurement
    delete_sim_events(scenario_id)
    delete_sim_transfers(scenario_id)
    delete_sim_procurement(scenario_id)
    
    # Reset scenario status to CREATED
    update_scenario_status(scenario_id, "CREATED")
    
    # Re-initialize from production
    initialize_simulation(scenario_id)
```

### Auto Cleanup
- Scheduled job runs every hour
- Deletes simulations with `status IN (COMPLETED, FAILED, CANCELLED)` AND `completed_at < NOW() - TTL`
- TTL configurable (default 24 hours)
- Preserves results summary for reporting

## Configuration Parameters

```python
SIMULATION_CONFIG = {
    "max_duration_days": 90,
    "default_ttl_hours": 24,
    "recommendation_frequency_days": 1,
    "emergency_auto_approve": True,
    "protected_days_of_supply": 7,
    "max_transfer_expiry_days": 60,
    "max_transport_hours": 72,
    "stockout_risk_threshold": 60,  # Trigger emergency response
    "procurement_lead_time_buffer_days": 2,
    "consumption_smoothing_days": 7,
    "expiry_check_enabled": True,
    "fefo_enforcement": True
}
```

## Testing Scenarios

### Test Case 1: Simple Demand Surge
- 2 hospitals, 1 medicine
- 2x demand for 14 days
- Verify transfers triggered, stockout prevented

### Test Case 2: Supply Disruption
- 3 hospitals, 5 medicines from 1 supplier
- Supplier fails for 21 days
- Verify alternative procurement, transfer network utilization

### Test Case 3: Facility Outage
- 1 hospital goes offline for 7 days
- Patients transferred to 2 others
- Verify demand redistribution, inventory freeze

### Test Case 4: Combined Pandemic
- 10 hospitals, 50 medicines
- 3x demand + supplier disruption + 1 facility outage
- 30 days
- Full network stress test

## API Integration

### Create Scenario
```http
POST /api/v1/simulator/scenarios
{
  "name": "Winter Flu Surge",
  "description": "2x respiratory demand for 60 days",
  "config": {
    "type": "DEMAND_SURGE",
    "parameters": {
      "demand_multiplier": 2.0,
      "duration_days": 60,
      "affected_medicine_categories": ["RESPIRATORY", "ANTIVIRAL"]
    }
  }
}
```

### Run Scenario
```http
POST /api/v1/simulator/scenarios/{id}/run
```

### Get Results
```http
GET /api/v1/simulator/scenarios/{id}
```

### List Scenarios
```http
GET /api/v1/simulator/scenarios?status=COMPLETED
```

### Delete Scenario
```http
DELETE /api/v1/simulator/scenarios/{id}
```