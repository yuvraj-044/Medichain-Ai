# MediChain AI - AI Engine Documentation

## Overview
The AI Engine provides deterministic, explainable algorithms for forecasting, stockout prediction, expiry analysis, redistribution optimization, and procurement planning. All algorithms use actual historical data, produce reproducible results, and include confidence/explanation outputs.

## Design Principles

1. **Deterministic**: Same input → same output (no randomness in production)
2. **Explainable**: Every recommendation includes factor breakdown
3. **Validated**: Models evaluated on holdout data with MAE/RMSE/MAPE
4. **Modular**: Each algorithm isolated, swappable, testable
5. **No Clinical Decisions**: AI recommends, humans approve

## Module Structure

```
app/ai/
├── forecasting/
│   ├── base.py              # Forecaster protocol
│   ├── moving_average.py    # Simple moving average
│   ├── exponential_smoothing.py  # Holt-Winters
│   ├── arima_model.py       # ARIMA/SARIMA
│   └── ensemble.py          # Weighted ensemble
├── stockout/
│   ├── calculator.py        # Days of supply, stockout probability
│   └── risk_scorer.py       # 0-100 risk score
├── expiry/
│   ├── analyzer.py          # Expiry distribution, FEFO
│   └── risk_scorer.py       # Expiry risk scoring
├── redistribution/
│   ├── optimizer.py         # Transfer quantity optimization
│   ├── matcher.py           # Donor-recipient matching
│   └── validator.py         # Business rule validation
├── procurement/
│   ├── planner.py           # Demand aggregation, reorder points
│   └── optimizer.py         # Order consolidation, budget allocation
└── explanation/
    └── generator.py         # Natural language explanations
```

## 1. Demand Forecasting

### Input Data
- Historical daily consumption per hospital per medicine (minimum 30 days, prefer 90+)
- Optional: patient days for normalization
- Optional: department-level breakdown

### Algorithms

#### A. Simple Moving Average (SMA) - Baseline
```python
def forecast_sma(consumption_series: List[float], window: int = 7, horizon: int = 7) -> List[float]:
    """Forecast using simple moving average of last `window` days."""
    if len(consumption_series) < window:
        window = len(consumption_series)
    avg = sum(consumption_series[-window:]) / window
    return [avg] * horizon
```

#### B. Weighted Moving Average (WMA)
```python
def forecast_wma(consumption_series: List[float], weights: List[float], horizon: int) -> List[float]:
    """Linear weights favoring recent days."""
    weights = weights[-len(consumption_series):] if len(weights) > len(consumption_series) else weights
    weighted_sum = sum(c * w for c, w in zip(consumption_series[-len(weights):], weights))
    avg = weighted_sum / sum(weights)
    return [avg] * horizon
```

#### C. Holt-Winters Exponential Smoothing (Additive)
```python
def forecast_holt_winters(
    series: List[float], 
    horizon: int,
    alpha: float = 0.3,   # Level smoothing
    beta: float = 0.1,    # Trend smoothing
    gamma: float = 0.1,   # Seasonal smoothing
    seasonal_period: int = 7
) -> List[float]:
    """Triple exponential smoothing with additive seasonality."""
    # Initialize
    level = series[0]
    trend = series[1] - series[0] if len(series) > 1 else 0
    seasonal = [series[i] - level for i in range(min(seasonal_period, len(series)))]
    
    # Fit
    for i, value in enumerate(series):
        seasonal_idx = i % seasonal_period
        prev_level = level
        level = alpha * (value - seasonal[seasonal_idx]) + (1 - alpha) * (prev_level + trend)
        trend = beta * (level - prev_level) + (1 - beta) * trend
        seasonal[seasonal_idx] = gamma * (value - level) + (1 - gamma) * seasonal[seasonal_idx]
    
    # Forecast
    forecasts = []
    for h in range(1, horizon + 1):
        seasonal_idx = (len(series) + h - 1) % seasonal_period
        forecast = level + h * trend + seasonal[seasonal_idx]
        forecasts.append(max(0, forecast))
    return forecasts
```

#### D. Ensemble Forecast (Default Production)
```python
def forecast_ensemble(
    series: List[float], 
    horizon: int,
    models: List[str] = ["sma", "wma", "holt_winters"],
    weights: Dict[str, float] = None
) -> ForecastResult:
    """Weighted ensemble of multiple models."""
    if weights is None:
        weights = {"sma": 0.2, "wma": 0.3, "holt_winters": 0.5}
    
    predictions = {}
    for model in models:
        if model == "sma":
            predictions[model] = forecast_sma(series, horizon=horizon)
        elif model == "wma":
            predictions[model] = forecast_wma(series, [0.1, 0.15, 0.2, 0.25, 0.3], horizon)
        elif model == "holt_winters":
            predictions[model] = forecast_holt_winters(series, horizon)
    
    # Weighted average
    ensemble = []
    for h in range(horizon):
        weighted = sum(predictions[m][h] * weights[m] for m in models)
        ensemble.append(weighted)
    
    # Prediction intervals (simplified)
    residuals = {m: calculate_residuals(series, predictions[m][:len(series)]) for m in models}
    mae = sum(np.mean(np.abs(r)) * weights[m] for m, r in residuals.items())
    
    return ForecastResult(
        predictions=ensemble,
        lower_bound=[max(0, p - 1.96 * mae) for p in ensemble],
        upper_bound=[p + 1.96 * mae for p in ensemble],
        model_weights=weights,
        mae=mae
    )
```

### Model Evaluation
```python
def evaluate_forecast(actual: List[float], predicted: List[float]) -> Dict[str, float]:
    """Calculate MAE, RMSE, MAPE, SMAPE."""
    actual = np.array(actual)
    predicted = np.array(predicted)
    
    mae = np.mean(np.abs(actual - predicted))
    rmse = np.sqrt(np.mean((actual - predicted) ** 2))
    mape = np.mean(np.abs((actual - predicted) / np.maximum(actual, 1))) * 100
    smape = np.mean(2 * np.abs(actual - predicted) / (np.abs(actual) + np.abs(predicted) + 1e-8)) * 100
    
    return {"mae": mae, "rmse": rmse, "mape": mape, "smape": smape}
```

### Forecast Output Schema
```python
@dataclass
class ForecastResult:
    predictions: List[float]           # Point forecasts
    lower_bound: List[float]           # 95% PI lower
    upper_bound: List[float]           # 95% PI upper
    model_weights: Dict[str, float]    # Ensemble weights
    mae: float                         # In-sample MAE
    horizon_days: int
    generated_at: datetime
```

## 2. Stockout Prediction

### Days of Supply Calculation
```python
def calculate_days_of_supply(
    current_stock: int,
    daily_forecast: List[float],
    safety_stock: int = 0
) -> float:
    """Calculate how many days current stock will last."""
    available = current_stock - safety_stock
    if available <= 0:
        return 0.0
    
    cumulative = 0
    for day, demand in enumerate(daily_forecast, 1):
        cumulative += demand
        if cumulative >= available:
            # Interpolate within the day
            prev_cumulative = cumulative - demand
            fraction = (available - prev_cumulative) / demand if demand > 0 else 0
            return day - 1 + fraction
    
    return len(daily_forecast)  # Stock lasts beyond forecast horizon
```

### Stockout Probability
```python
def calculate_stockout_probability(
    current_stock: int,
    forecast_distribution: List[Tuple[float, float]],  # (mean, std) per day
    safety_stock: int = 0
) -> float:
    """Probability of stockout within forecast horizon using normal approximation."""
    available = current_stock - safety_stock
    if available <= 0:
        return 1.0
    
    # Simulate cumulative demand distribution
    # Mean and variance of sum = sum of means, sum of variances (independent)
    total_mean = sum(d[0] for d in forecast_distribution)
    total_var = sum(d[1]**2 for d in forecast_distribution)
    total_std = math.sqrt(total_var)
    
    if total_std == 0:
        return 1.0 if total_mean >= available else 0.0
    
    # P(cumulative demand > available) = 1 - CDF(available)
    z = (available - total_mean) / total_std
    prob = 1 - stats.norm.cdf(z)
    return max(0.0, min(1.0, prob))
```

### Risk Scoring (0-100)
```python
def calculate_stockout_risk_score(
    days_of_supply: float,
    stockout_probability: float,
    medicine_criticality: str,  # CRITICAL, HIGH, MEDIUM, LOW
    forecast_confidence: float  # 0-1, based on data quality & model MAE
) -> int:
    """Composite risk score 0-100."""
    # Base score from days of supply (0 days = 100, 30+ days = 0)
    dos_score = max(0, 100 - (days_of_supply / 30 * 100))
    
    # Probability component
    prob_score = stockout_probability * 100
    
    # Criticality multiplier
    criticality_weights = {"CRITICAL": 1.5, "HIGH": 1.2, "MEDIUM": 1.0, "LOW": 0.8}
    criticality_mult = criticality_weights.get(medicine_criticality, 1.0)
    
    # Confidence adjustment (lower confidence → higher risk)
    confidence_adj = (1 - forecast_confidence) * 20
    
    raw_score = (dos_score * 0.4 + prob_score * 0.4) * criticality_mult + confidence_adj
    return min(100, max(0, int(raw_score)))
```

### Risk Levels
| Score | Level | Action |
|-------|-------|--------|
| 80-100 | CRITICAL | Immediate transfer/procurement |
| 60-79 | HIGH | Expedited transfer, urgent procurement |
| 40-59 | MEDIUM | Plan transfer, standard procurement |
| 20-39 | LOW | Monitor, routine procurement |
| 0-19 | MINIMAL | No action needed |

## 3. Expiry Intelligence

### Expiry Analysis
```python
def analyze_expiry_risk(
    batches: List[Batch],  # {batch_id, quantity, expiry_date}
    current_date: date,
    forecast_daily_demand: float,
    alert_windows: List[int] = [30, 60, 90, 180]
) -> ExpiryAnalysis:
    """Analyze expiry risk across all batches."""
    total_qty = sum(b.quantity for b in batches)
    if total_qty == 0:
        return ExpiryAnalysis(risk_score=0, expiring_value=0, batches_at_risk=[])
    
    batches_at_risk = []
    expiring_value = 0
    
    for batch in sorted(batches, key=lambda b: b.expiry_date):
        days_to_expiry = (batch.expiry_date - current_date).days
        if days_to_expiry < 0:
            # Already expired
            batches_at_risk.append({
                "batch_id": batch.batch_id,
                "quantity": batch.quantity,
                "days_to_expiry": days_to_expiry,
                "status": "EXPIRED",
                "risk_level": "CRITICAL"
            })
            expiring_value += batch.quantity * batch.unit_cost
        elif days_to_expiry <= 30:
            batches_at_risk.append({
                "batch_id": batch.batch_id,
                "quantity": batch.quantity,
                "days_to_expiry": days_to_expiry,
                "status": "EXPIRING_SOON",
                "risk_level": "CRITICAL"
            })
            expiring_value += batch.quantity * batch.unit_cost
        elif days_to_expiry <= 60:
            batches_at_risk.append({
                "batch_id": batch.batch_id,
                "quantity": batch.quantity,
                "days_to_expiry": days_to_expiry,
                "status": "NEAR_EXPIRY",
                "risk_level": "HIGH"
            })
        elif days_to_expiry <= 90:
            batches_at_risk.append({
                "batch_id": batch.batch_id,
                "quantity": batch.quantity,
                "days_to_expiry": days_to_expiry,
                "status": "MODERATE_RISK",
                "risk_level": "MEDIUM"
            })
    
    # Risk score: weighted by quantity and urgency
    risk_score = calculate_expiry_risk_score(batches_at_risk, total_qty)
    
    # FEFO recommendation
    fefo_order = [b.batch_id for b in sorted(batches, key=lambda b: b.expiry_date)]
    
    return ExpiryAnalysis(
        risk_score=risk_score,
        expiring_value=expiring_value,
        batches_at_risk=batches_at_risk,
        fefo_consumption_order=fefo_order,
        days_until_first_expiry=min((b.expiry_date - current_date).days for b in batches) if batches else None
    )
```

### Expiry Risk Score
```python
def calculate_expiry_risk_score(batches_at_risk: List[Dict], total_qty: int) -> int:
    """0-100 expiry risk score."""
    if not batches_at_risk:
        return 0
    
    weights = {"EXPIRED": 100, "EXPIRING_SOON": 80, "NEAR_EXPIRY": 50, "MODERATE_RISK": 20}
    weighted_sum = sum(
        b["quantity"] * weights.get(b["risk_level"], 0) 
        for b in batches_at_risk
    )
    return min(100, int(weighted_sum / total_qty))
```

## 4. Redistribution Optimization

### Donor Eligibility
```python
def find_eligible_donors(
    medicine_id: UUID,
    recipient_hospital_id: UUID,
    required_qty: int,
    hospitals: List[Hospital],
    inventory: Dict[UUID, List[Batch]],  # hospital_id -> batches
    protected_days: int = 7,
    max_expiry_days: int = 60,
    transport_matrix: Dict[Tuple[UUID, UUID], float] = None  # hours
) -> List[DonorCandidate]:
    """Find hospitals that can donate without compromising their own supply."""
    candidates = []
    
    for hospital in hospitals:
        if hospital.id == recipient_hospital_id:
            continue
        
        batches = inventory.get(hospital.id, [])
        # Filter: not expired, not near expiry, not reserved
        available_batches = [
            b for b in batches
            if b.expiry_date > date.today() + timedelta(days=max_expiry_days)
            and b.quantity_on_hand > b.quantity_reserved
        ]
        
        if not available_batches:
            continue
        
        total_available = sum(b.quantity_on_hand - b.quantity_reserved for b in available_batches)
        
        # Calculate donor's own protected requirement
        donor_daily_demand = get_average_daily_demand(hospital.id, medicine_id)
        protected_qty = int(donor_daily_demand * protected_days) + hospital.safety_stock.get(medicine_id, 0)
        
        transferable = max(0, total_available - protected_qty)
        
        if transferable <= 0:
            continue
        
        # Transport feasibility
        transport_hours = transport_matrix.get((hospital.id, recipient_hospital_id), 24) if transport_matrix else 24
        if transport_hours > 72:  # Max 3 days transport
            continue
        
        # Storage compatibility
        if not check_storage_compatibility(hospital.id, medicine_id):
            continue
        
        candidates.append(DonorCandidate(
            hospital_id=hospital.id,
            hospital_name=hospital.name,
            transferable_qty=transferable,
            available_batches=available_batches,
            transport_hours=transport_hours,
            distance_km=calculate_distance(hospital, recipient_hospital),
            daily_demand=donor_daily_demand
        ))
    
    # Sort by: transferable qty (desc), distance (asc), transport time (asc)
    candidates.sort(key=lambda c: (-c.transferable_qty, c.distance_km, c.transport_hours))
    return candidates
```

### Recipient Need
```python
def find_recipients_in_need(
    medicine_id: UUID,
    hospitals: List[Hospital],
    inventory: Dict[UUID, List[Batch]],
    risk_threshold: int = 40  # MEDIUM risk
) -> List[RecipientNeed]:
    """Find hospitals with stockout risk above threshold."""
    recipients = []
    
    for hospital in hospitals:
        batches = inventory.get(hospital.id, [])
        current_stock = sum(b.quantity_on_hand - b.quantity_reserved for b in batches)
        
        if current_stock <= 0:
            risk_score = 100
        else:
            forecast = generate_forecast(hospital.id, medicine_id, horizon_days=30)
            days_supply = calculate_days_of_supply(current_stock, forecast.predictions)
            stockout_prob = calculate_stockout_probability(current_stock, forecast.distribution)
            risk_score = calculate_stockout_risk_score(
                days_supply, stockout_prob, 
                get_medicine_criticality(medicine_id),
                forecast.confidence
            )
        
        if risk_score >= risk_threshold:
            daily_demand = get_average_daily_demand(hospital.id, medicine_id)
            safety_stock = hospital.safety_stock.get(medicine_id, 0)
            lead_time = get_procurement_lead_time(hospital.id, medicine_id)
            
            # Required = lead_time demand + safety - current
            required = int(daily_demand * lead_time) + safety_stock - current_stock
            required = max(required, 1)
            
            recipients.append(RecipientNeed(
                hospital_id=hospital.id,
                hospital_name=hospital.name,
                current_stock=current_stock,
                risk_score=risk_score,
                required_qty=required,
                daily_demand=daily_demand,
                lead_time_days=lead_time
            ))
    
    recipients.sort(key=lambda r: (-r.risk_score, -r.required_qty))
    return recipients
```

### Transfer Matching & Optimization
```python
def optimize_transfers(
    donors: List[DonorCandidate],
    recipients: List[RecipientNeed],
    medicine_id: UUID,
    max_transfers_per_recipient: int = 3
) -> List[TransferProposal]:
    """Match donors to recipients to maximize coverage."""
    proposals = []
    remaining_donors = {d.hospital_id: d.transferable_qty for d in donors}
    donor_batches = {d.hospital_id: d.available_batches for d in donors}
    
    for recipient in recipients:
        needed = recipient.required_qty
        recipient_proposals = []
        
        for donor in donors:
            if needed <= 0:
                break
            if remaining_donors[donor.hospital_id] <= 0:
                continue
            
            transfer_qty = min(needed, remaining_donors[donor.hospital_id])
            
            # Select batches (FEFO - earliest expiry first)
            selected_batches = select_batches_fefo(
                donor_batches[donor.hospital_id],
                transfer_qty
            )
            
            if not selected_batches:
                continue
            
            proposal = TransferProposal(
                from_hospital_id=donor.hospital_id,
                to_hospital_id=recipient.hospital_id,
                medicine_id=medicine_id,
                batches=selected_batches,
                total_quantity=transfer_qty,
                transport_hours=donor.transport_hours,
                estimated_cost=calculate_transport_cost(donor, recipient, transfer_qty),
                priority=map_risk_to_priority(recipient.risk_score),
                rationale=generate_transfer_rationale(donor, recipient, transfer_qty)
            )
            
            if validate_transfer(proposal):
                recipient_proposals.append(proposal)
                remaining_donors[donor.hospital_id] -= transfer_qty
                needed -= transfer_qty
        
        # Limit transfers per recipient
        proposals.extend(recipient_proposals[:max_transfers_per_recipient])
    
    return proposals
```

### Transfer Validation
```python
def validate_transfer(proposal: TransferProposal) -> ValidationResult:
    """Validate all business rules for a transfer."""
    errors = []
    warnings = []
    
    # 1. No expired/near-expiry medicine
    for batch in proposal.batches:
        if batch.expiry_date <= date.today():
            errors.append(f"Batch {batch.batch_number} is expired")
        elif (batch.expiry_date - date.today()).days < 30:
            warnings.append(f"Batch {batch.batch_number} expires in {(batch.expiry_date - date.today()).days} days")
    
    # 2. Not reserved stock
    for batch in proposal.batches:
        if batch.quantity_on_hand <= batch.quantity_reserved:
            errors.append(f"Batch {batch.batch_number} has no available stock")
    
    # 3. Donor protected stock maintained
    donor = get_hospital(proposal.from_hospital_id)
    donor_daily = get_average_daily_demand(donor.id, proposal.medicine_id)
    protected = int(donor_daily * PROTECTED_DAYS) + donor.safety_stock.get(proposal.medicine_id, 0)
    donor_remaining = get_available_stock(donor.id, proposal.medicine_id) - proposal.total_quantity
    if donor_remaining < protected:
        errors.append(f"Transfer would reduce donor below protected stock ({donor_remaining} < {protected})")
    
    # 4. Storage compatibility
    if not check_storage_compatibility(proposal.from_hospital_id, proposal.medicine_id):
        errors.append("Donor storage incompatible")
    if not check_storage_compatibility(proposal.to_hospital_id, proposal.medicine_id):
        errors.append("Recipient storage incompatible")
    
    # 5. Transport feasibility
    if proposal.transport_hours > MAX_TRANSPORT_HOURS:
        errors.append(f"Transport time {proposal.transport_hours}h exceeds maximum {MAX_TRANSPORT_HOURS}h")
    
    # 6. Medicine compatibility (if substitution)
    if proposal.is_substitution:
        if not check_substitution_compatibility(proposal.original_medicine_id, proposal.medicine_id):
            errors.append("Medicines are not therapeutic substitutes")
    
    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings
    )
```

## 5. Procurement Planning

### Reorder Point Calculation
```python
def calculate_reorder_point(
    daily_demand: float,
    lead_time_days: int,
    safety_stock: int,
    service_level: float = 0.95
) -> int:
    """Calculate reorder point with safety stock."""
    # Basic: lead_time_demand + safety_stock
    lead_time_demand = daily_demand * lead_time_days
    
    # Service level adjustment (simplified)
    # For normal distribution: z * sigma * sqrt(lead_time)
    # Using demand variability estimate
    demand_cv = 0.3  # Coefficient of variation estimate
    demand_std = daily_demand * demand_cv
    z_score = stats.norm.ppf(service_level)
    safety_adjustment = z_score * demand_std * math.sqrt(lead_time_days)
    
    return int(math.ceil(lead_time_demand + safety_stock + safety_adjustment))
```

### Economic Order Quantity
```python
def calculate_eoq(
    annual_demand: float,
    ordering_cost: float,
    holding_cost_rate: float,
    unit_cost: float
) -> int:
    """Classic EOQ formula."""
    if holding_cost_rate <= 0 or unit_cost <= 0:
        return int(annual_demand / 12)  # Monthly order fallback
    
    holding_cost = unit_cost * holding_cost_rate
    eoq = math.sqrt(2 * annual_demand * ordering_cost / holding_cost)
    return max(1, int(eoq))
```

### Procurement Plan Generation
```python
def generate_procurement_plan(
    hospital_ids: List[UUID],
    horizon_days: int = 90
) -> ProcurementPlan:
    """Generate consolidated procurement plan."""
    items = []
    
    for hospital_id in hospital_ids:
        for medicine_id in get_active_medicines(hospital_id):
            current_stock = get_available_stock(hospital_id, medicine_id)
            forecast = generate_forecast(hospital_id, medicine_id, horizon_days)
            total_demand = sum(forecast.predictions)
            
            daily_demand = get_average_daily_demand(hospital_id, medicine_id)
            lead_time = get_procurement_lead_time(hospital_id, medicine_id)
            safety_stock = get_safety_stock(hospital_id, medicine_id)
            
            # Projected stock at lead time
            lead_time_demand = daily_demand * lead_time
            projected_stock = current_stock - lead_time_demand
            
            if projected_stock <= safety_stock:
                reorder_point = calculate_reorder_point(daily_demand, lead_time, safety_stock)
                eoq = calculate_eoq(
                    annual_demand=daily_demand * 365,
                    ordering_cost=50,  # Estimated
                    holding_cost_rate=0.2,
                    unit_cost=get_unit_cost(hospital_id, medicine_id)
                )
                
                # Order quantity: max of EOQ and deficit
                deficit = total_demand + safety_stock - current_stock
                order_qty = max(eoq, int(math.ceil(deficit)))
                
                items.append(ProcurementItem(
                    hospital_id=hospital_id,
                    medicine_id=medicine_id,
                    current_stock=current_stock,
                    projected_demand=total_demand,
                    reorder_point=reorder_point,
                    suggested_quantity=order_qty,
                    eoq=eoq,
                    lead_time_days=lead_time,
                    priority=calculate_procurement_priority(projected_stock, safety_stock)
                ))
    
    # Consolidate by supplier/medicine for volume discounts
    consolidated = consolidate_orders(items)
    
    return ProcurementPlan(
        items=consolidated,
        total_estimated_cost=sum(i.suggested_quantity * i.unit_cost for i in consolidated),
        generated_at=datetime.utcnow(),
        horizon_days=horizon_days
    )
```

## 6. Explanation Generation

### Natural Language Explanations
```python
def generate_forecast_explanation(
    hospital_name: str,
    medicine_name: str,
    forecast: ForecastResult,
    current_stock: int,
    risk_score: int
) -> str:
    """Generate human-readable explanation."""
    avg_daily = sum(forecast.predictions) / len(forecast.predictions)
    days_supply = calculate_days_of_supply(current_stock, forecast.predictions)
    
    model_names = {
        "sma": "Simple Moving Average",
        "wma": "Weighted Moving Average", 
        "holt_winters": "Holt-Winters Exponential Smoothing"
    }
    models_used = ", ".join(model_names.get(m, m) for m in forecast.model_weights.keys())
    
    risk_level = get_risk_level(risk_score)
    
    explanation = (
        f"Forecast for {medicine_name} at {hospital_name}:\n"
        f"- Predicted average daily consumption: {avg_daily:.1f} units\n"
        f"- Current available stock: {current_stock} units\n"
        f"- Estimated days of supply: {days_supply:.1f} days\n"
        f"- Stockout risk: {risk_level} ({risk_score}/100)\n"
        f"- Models used: {models_used}\n"
        f"- Forecast confidence: {forecast.confidence:.0%} (based on historical MAE: {forecast.mae:.2f})"
    )
    
    if days_supply < 7:
        explanation += "\n⚠️ URGENT: Stock will run out within a week. Immediate action required."
    elif days_supply < 14:
        explanation += "\n⚠️ WARNING: Stock will run out within two weeks. Plan transfer or procurement."
    
    return explanation


def generate_transfer_explanation(proposal: TransferProposal) -> str:
    """Explain why this transfer was recommended."""
    donor = get_hospital(proposal.from_hospital_id)
    recipient = get_hospital(proposal.to_hospital_id)
    medicine = get_medicine(proposal.medicine_id)
    
    donor_stock = get_available_stock(donor.id, proposal.medicine_id)
    recipient_stock = get_available_stock(recipient.id, proposal.medicine_id)
    recipient_risk = get_stockout_risk(recipient.id, proposal.medicine_id)
    
    explanation = (
        f"Transfer Recommendation: {proposal.total_quantity} units of {medicine.generic_name} {medicine.strength}\n"
        f"From: {donor.name} (Stock: {donor_stock}, Surplus: {donor_stock - proposal.total_quantity})\n"
        f"To: {recipient.name} (Stock: {recipient_stock}, Risk: {recipient_risk}/100)\n"
        f"Transport: {proposal.transport_hours:.1f} hours\n"
        f"Batches: {', '.join(b.batch_number for b in proposal.batches)} (FEFO selection)\n"
        f"Rationale: {proposal.rationale}"
    )
    return explanation
```

## 7. Evaluation Metrics

### Forecasting Metrics
| Metric | Formula | Target |
|--------|---------|--------|
| MAE | mean(|actual - predicted|) | < 15% of mean demand |
| RMSE | sqrt(mean((actual - predicted)²)) | < 20% of mean demand |
| MAPE | mean(|actual - predicted|/actual) | < 25% |
| SMAPE | 2*|actual-predicted|/(|actual|+|predicted|) | < 20% |
| Coverage | % actual within 95% PI | 90-95% |

### Stockout Prediction Metrics
| Metric | Definition |
|--------|------------|
| Precision | TP / (TP + FP) - of predicted stockouts, how many occurred |
| Recall | TP / (TP + FN) - of actual stockouts, how many predicted |
| F1 | Harmonic mean of precision/recall |
| Lead Time | Days between prediction and actual stockout |

### Redistribution Metrics
| Metric | Definition |
|--------|------------|
| Fill Rate | % of recipient need met by transfers |
| Donor Safety | % of transfers maintaining donor protected stock |
| Transfer Efficiency | Completed transfers / Proposed transfers |
| Cost Savings | Procurement cost avoided vs transfer cost |

## 8. Configuration Parameters

```python
# Forecasting
FORECAST_HORIZONS = [7, 14, 30, 60, 90]
DEFAULT_HORIZON = 30
MIN_HISTORY_DAYS = 30
PREFERRED_HISTORY_DAYS = 90
ENSEMBLE_WEIGHTS = {"sma": 0.2, "wma": 0.3, "holt_winters": 0.5}

# Stockout
PROTECTED_DAYS_OF_SUPPLY = 7
STOCKOUT_RISK_THRESHOLDS = {"critical": 80, "high": 60, "medium": 40, "low": 20}
SAFETY_STOCK_MULTIPLIER = 1.5

# Expiry
EXPIRY_ALERT_WINDOWS = [30, 60, 90, 180]
MAX_TRANSFER_EXPIRY_DAYS = 60

# Redistribution
MAX_TRANSPORT_HOURS = 72
MAX_TRANSFERS_PER_RECIPIENT = 3
MIN_TRANSFER_QTY = 1

# Procurement
DEFAULT_SERVICE_LEVEL = 0.95
DEFAULT_HOLDING_COST_RATE = 0.2
DEFAULT_ORDERING_COST = 50
EOQ_MIN_MONTHS_SUPPLY = 1

# Evaluation
EVALUATION_HOLDOUT_DAYS = 30
RETRAIN_FREQUENCY_DAYS = 7
```

## 9. Testing Requirements

- Unit tests for each algorithm with known inputs/outputs
- Property-based tests (e.g., forecast never negative)
- Integration tests with realistic simulated data
- Benchmark tests for performance
- Evaluation script comparing models on historical data