"""
Simulation Comparison Module

Provides before/after comparison between baseline and scenario results.
Supports multiple independent simulation runs.
"""
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import date, datetime
from uuid import UUID
from enum import Enum
import statistics


class ComparisonMetric(str, Enum):
    """Metrics to compare"""
    TOTAL_STOCK = "total_stock"
    AVAILABLE_STOCK = "available_stock"
    SHORTAGE_EVENTS = "shortage_events"
    DAYS_OF_SUPPLY = "days_of_supply"
    STOCKOUT_PROBABILITY = "stockout_probability"
    TRANSFERS_NEEDED = "transfers_needed"
    PROCUREMENT_ORDERS = "procurement_orders"
    EXPIRY_WASTE = "expiry_waste"
    ESTIMATED_COST = "estimated_cost"
    HOSPITALS_AT_RISK = "hospitals_at_risk"


@dataclass
class MetricComparison:
    """Comparison of a single metric"""
    metric: ComparisonMetric
    baseline_value: float
    scenario_value: float
    absolute_change: float
    relative_change_pct: float
    direction: str  # "improved", "worsened", "unchanged"
    interpretation: str


@dataclass
class HospitalComparison:
    """Per-hospital comparison"""
    hospital_id: UUID
    hospital_name: str
    metrics: List[MetricComparison]
    overall_impact: str  # "POSITIVE", "NEGATIVE", "NEUTRAL"
    key_changes: List[str]


@dataclass
class MedicineComparison:
    """Per-medicine comparison"""
    medicine_id: UUID
    medicine_name: str
    metrics: List[MetricComparison]
    overall_impact: str
    key_changes: List[str]


@dataclass
class NetworkComparison:
    """Network-wide comparison"""
    baseline: Dict[str, Any]
    scenario: Dict[str, Any]
    metrics: List[MetricComparison]
    summary: str
    risk_level_change: str  # "ESCALATED", "DE_ESCALATED", "UNCHANGED"


@dataclass
class SimulationComparisonResult:
    """Complete comparison result"""
    scenario_id: UUID
    scenario_name: str
    baseline_scenario_id: Optional[UUID]
    comparison_date: datetime
    network_comparison: NetworkComparison
    hospital_comparisons: List[HospitalComparison]
    medicine_comparisons: List[MedicineComparison]
    key_insights: List[str]
    recommended_actions: List[str]


class SimulationComparison:
    """
    Compares simulation results against baseline or between scenarios.
    """

    def __init__(self):
        pass

    def compare_with_baseline(
        self,
        baseline: Dict[str, Any],
        scenario: Dict[str, Any],
        scenario_id: UUID,
        scenario_name: str,
        baseline_scenario_id: Optional[UUID] = None,
    ) -> SimulationComparisonResult:
        """
        Compare scenario results against baseline (pre-crisis state).

        Args:
            baseline: Baseline simulation result dictionary
            scenario: Scenario simulation result dictionary
            scenario_id: Scenario UUID
            scenario_name: Scenario name
            baseline_scenario_id: Optional baseline scenario UUID

        Returns:
            Complete comparison result
        """
        comparison_date = datetime.utcnow()

        # Network-level comparison
        network_comp = self._compare_network(baseline, scenario)

        # Hospital-level comparisons
        hospital_comps = self._compare_hospitals(
            baseline.get("hospital_results", []),
            scenario.get("hospital_results", []),
        )

        # Medicine-level comparisons
        medicine_comps = self._compare_medicines(
            baseline.get("medicine_results", []),
            scenario.get("medicine_results", []),
        )

        # Generate insights
        insights = self._generate_insights(network_comp, hospital_comps, medicine_comps)

        # Generate recommendations
        recommendations = self._generate_recommendations(network_comp, hospital_comps)

        return SimulationComparisonResult(
            scenario_id=scenario_id,
            scenario_name=scenario_name,
            baseline_scenario_id=baseline_scenario_id,
            comparison_date=comparison_date,
            network_comparison=network_comp,
            hospital_comparisons=hospital_comps,
            medicine_comparisons=medicine_comps,
            key_insights=insights,
            recommended_actions=recommendations,
        )

    def compare_multiple_runs(
        self,
        runs: List[Dict[str, Any]],
        scenario_names: List[str],
    ) -> Dict[str, Any]:
        """
        Compare multiple independent simulation runs of the same scenario.

        Args:
            runs: List of simulation result dictionaries
            scenario_names: Names for each run

        Returns:
            Statistical comparison across runs
        """
        if len(runs) != len(scenario_names):
            raise ValueError("Number of runs must match number of names")

        # Collect key metrics across runs
        metrics = {
            "total_stockouts": [],
            "critical_gaps": [],
            "recommended_transfers": [],
            "emergency_procurement": [],
            "estimated_cost": [],
            "duration_days": [],
            "hospitals_affected": [],
        }

        for run in runs:
            metrics["total_stockouts"].append(run.get("projected_stockouts", 0))
            metrics["critical_gaps"].append(run.get("critical_gaps", 0))
            metrics["recommended_transfers"].append(run.get("recommended_transfers", 0))
            metrics["emergency_procurement"].append(run.get("emergency_procurement_needed", 0))
            metrics["estimated_cost"].append(run.get("estimated_cost", 0))
            metrics["duration_days"].append(len(run.get("daily_snapshots", [])))
            metrics["hospitals_affected"].append(sum(1 for h in run.get("hospital_results", []) if h.get("stockout_events", 0) > 0))

        # Compute statistics
        stats = {}
        for metric_name, values in metrics.items():
            if values:
                stats[metric_name] = {
                    "min": min(values),
                    "max": max(values),
                    "mean": statistics.mean(values),
                    "median": statistics.median(values),
                    "stdev": statistics.stdev(values) if len(values) > 1 else 0,
                    "values": values,
                }

        # Stability assessment
        stability = self._assess_stability(stats)

        return {
            "run_count": len(runs),
            "scenario_names": scenario_names,
            "statistics": stats,
            "stability": stability,
            "conclusion": self._stability_conclusion(stability),
        }

    def _compare_network(
        self,
        baseline: Dict[str, Any],
        scenario: Dict[str, Any],
    ) -> NetworkComparison:
        """Compare network-level metrics"""
        baseline_summary = baseline.get("summary", {})
        scenario_summary = scenario.get("summary", {})

        metrics = []

        # Define metrics to compare
        metric_defs = [
            (ComparisonMetric.TOTAL_STOCK, "total_hospitals", 1, "More hospitals in simulation"),
            (ComparisonMetric.SHORTAGE_EVENTS, "projected_stockouts", -1, "More stockouts = worse"),
            (ComparisonMetric.TRANSFERS_NEEDED, "recommended_transfers", -1, "More transfers = worse"),
            (ComparisonMetric.PROCUREMENT_ORDERS, "emergency_procurement_needed", -1, "More procurement = worse"),
            (ComparisonMetric.ESTIMATED_COST, "estimated_cost", -1, "Higher cost = worse"),
            (ComparisonMetric.HOSPITALS_AT_RISK, "critical_gaps", -1, "More critical gaps = worse"),
        ]

        for metric, key, direction, interpretation in metric_defs:
            b_val = float(baseline_summary.get(key, 0))
            s_val = float(scenario_summary.get(key, 0))

            abs_change = s_val - b_val
            rel_change = (abs_change / b_val * 100) if b_val != 0 else 0

            # Determine direction based on metric polarity
            if direction > 0:
                # Higher is better
                if rel_change > 5:
                    direction_str = "improved"
                elif rel_change < -5:
                    direction_str = "worsened"
                else:
                    direction_str = "unchanged"
            else:
                # Lower is better
                if rel_change < -5:
                    direction_str = "improved"
                elif rel_change > 5:
                    direction_str = "worsened"
                else:
                    direction_str = "unchanged"

            metrics.append(MetricComparison(
                metric=metric,
                baseline_value=b_val,
                scenario_value=s_val,
                absolute_change=abs_change,
                relative_change_pct=rel_change,
                direction=direction_str,
                interpretation=interpretation,
            ))

        # Overall risk level change
        b_critical = baseline_summary.get("critical_gaps", 0)
        s_critical = scenario_summary.get("critical_gaps", 0)
        if s_critical > b_critical:
            risk_change = "ESCALATED"
        elif s_critical < b_critical:
            risk_change = "DE_ESCALATED"
        else:
            risk_change = "UNCHANGED"

        # Generate summary
        worsened = sum(1 for m in metrics if m.direction == "worsened")
        improved = sum(1 for m in metrics if m.direction == "improved")

        if worsened > improved:
            summary = f"Scenario worsens network position: {worsened} metrics worsened, {improved} improved."
        elif improved > worsened:
            summary = f"Scenario improves network position: {improved} metrics improved, {worsened} worsened."
        else:
            summary = f"Scenario has mixed impact: {improved} improved, {worsened} worsened, {len(metrics) - improved - worsened} unchanged."

        return NetworkComparison(
            baseline=baseline_summary,
            scenario=scenario_summary,
            metrics=metrics,
            summary=summary,
            risk_level_change=risk_change,
        )

    def _compare_hospitals(
        self,
        baseline_hospitals: List[Dict],
        scenario_hospitals: List[Dict],
    ) -> List[HospitalComparison]:
        """Compare hospital-level results"""
        # Index by hospital_id
        baseline_by_id = {h["hospital_id"]: h for h in baseline_hospitals}
        scenario_by_id = {h["hospital_id"]: h for h in scenario_hospitals}

        all_ids = set(baseline_by_id.keys()) | set(scenario_by_id.keys())

        comparisons = []
        for h_id in all_ids:
            b = baseline_by_id.get(h_id, {})
            s = scenario_by_id.get(h_id, {})

            metrics = []

            # Stock change
            b_stock = b.get("initial_total_stock", 0)
            s_stock = s.get("final_total_stock", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.AVAILABLE_STOCK,
                b_stock, s_stock, -1, "Stock decrease = worse"
            ))

            # Stockout events
            b_stockouts = b.get("stockout_events", 0)
            s_stockouts = s.get("stockout_events", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.SHORTAGE_EVENTS,
                b_stockouts, s_stockouts, -1, "More stockouts = worse"
            ))

            # Transfers
            b_transfers = b.get("transfers_received", 0) + b.get("transfers_sent", 0)
            s_transfers = s.get("transfers_received", 0) + s.get("transfers_sent", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.TRANSFERS_NEEDED,
                b_transfers, s_transfers, -1, "More transfers = worse"
            ))

            # Waste
            b_waste = b.get("waste_from_expiry", 0)
            s_waste = s.get("waste_from_expiry", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.EXPIRY_WASTE,
                b_waste, s_waste, -1, "More waste = worse"
            ))

            # Overall impact
            worsened = sum(1 for m in metrics if m.direction == "worsened")
            improved = sum(1 for m in metrics if m.direction == "improved")
            if worsened > improved:
                overall = "NEGATIVE"
            elif improved > worsened:
                overall = "POSITIVE"
            else:
                overall = "NEUTRAL"

            # Key changes
            key_changes = []
            for m in metrics:
                if m.direction != "unchanged":
                    key_changes.append(f"{m.metric.value}: {m.baseline_value:.0f} -> {m.scenario_value:.0f} ({m.relative_change_pct:+.1f}%)")

            comparisons.append(HospitalComparison(
                hospital_id=UUID(h_id) if isinstance(h_id, str) else h_id,
                hospital_name=b.get("hospital_name") or s.get("hospital_name", "Unknown"),
                metrics=metrics,
                overall_impact=overall,
                key_changes=key_changes,
            ))

        return comparisons

    def _compare_medicines(
        self,
        baseline_medicines: List[Dict],
        scenario_medicines: List[Dict],
    ) -> List[MedicineComparison]:
        """Compare medicine-level results"""
        baseline_by_id = {m["medicine_id"]: m for m in baseline_medicines}
        scenario_by_id = {m["medicine_id"]: m for m in scenario_medicines}

        all_ids = set(baseline_by_id.keys()) | set(scenario_by_id.keys())

        comparisons = []
        for m_id in all_ids:
            b = baseline_by_id.get(m_id, {})
            s = scenario_by_id.get(m_id, {})

            metrics = []

            # Network shortage peak
            b_shortage = b.get("network_shortage_peak", 0)
            s_shortage = s.get("network_shortage_peak", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.SHORTAGE_EVENTS,
                b_shortage, s_shortage, -1, "Higher peak shortage = worse"
            ))

            # Transfers executed
            b_transfers = b.get("transfers_executed", 0)
            s_transfers = s.get("transfers_executed", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.TRANSFERS_NEEDED,
                b_transfers, s_transfers, -1, "More transfers = worse"
            ))

            # Procurement
            b_proc = b.get("procurement_executed", 0)
            s_proc = s.get("procurement_executed", 0)
            metrics.append(self._create_metric_comparison(
                ComparisonMetric.PROCUREMENT_ORDERS,
                b_proc, s_proc, -1, "More procurement = worse"
            ))

            # Overall
            worsened = sum(1 for m in metrics if m.direction == "worsened")
            improved = sum(1 for m in metrics if m.direction == "improved")
            if worsened > improved:
                overall = "NEGATIVE"
            elif improved > worsened:
                overall = "POSITIVE"
            else:
                overall = "NEUTRAL"

            key_changes = []
            for m in metrics:
                if m.direction != "unchanged":
                    key_changes.append(f"{m.metric.value}: {m.baseline_value:.0f} -> {m.scenario_value:.0f} ({m.relative_change_pct:+.1f}%)")

            comparisons.append(MedicineComparison(
                medicine_id=UUID(m_id) if isinstance(m_id, str) else m_id,
                medicine_name=b.get("medicine_name") or s.get("medicine_name", "Unknown"),
                metrics=metrics,
                overall_impact=overall,
                key_changes=key_changes,
            ))

        return comparisons

    def _create_metric_comparison(
        self,
        metric: ComparisonMetric,
        baseline: float,
        scenario: float,
        direction_polarity: int,
        interpretation: str,
    ) -> MetricComparison:
        """Create a metric comparison"""
        abs_change = scenario - baseline
        rel_change = (abs_change / baseline * 100) if baseline != 0 else 0

        if direction_polarity > 0:
            if rel_change > 5:
                direction = "improved"
            elif rel_change < -5:
                direction = "worsened"
            else:
                direction = "unchanged"
        else:
            if rel_change < -5:
                direction = "improved"
            elif rel_change > 5:
                direction = "worsened"
            else:
                direction = "unchanged"

        return MetricComparison(
            metric=metric,
            baseline_value=baseline,
            scenario_value=scenario,
            absolute_change=abs_change,
            relative_change_pct=rel_change,
            direction=direction,
            interpretation=interpretation,
        )

    def _generate_insights(
        self,
        network: NetworkComparison,
        hospitals: List[HospitalComparison],
        medicines: List[MedicineComparison],
    ) -> List[str]:
        """Generate key insights from comparison"""
        insights = []

        # Network risk
        if network.risk_level_change == "ESCALATED":
            insights.append("Network risk level has ESCALATED - more hospitals face critical gaps")
        elif network.risk_level_change == "DE_ESCALATED":
            insights.append("Network risk level has DE-ESCALATED - fewer critical gaps")

        # Most affected hospitals
        negative_hospitals = [h for h in hospitals if h.overall_impact == "NEGATIVE"]
        if negative_hospitals:
            top = sorted(negative_hospitals, key=lambda h: sum(1 for m in h.metrics if m.direction == "worsened"), reverse=True)[:3]
            names = ", ".join(h.hospital_name for h in top)
            insights.append(f"Most negatively impacted hospitals: {names}")

        # Most affected medicines
        negative_medicines = [m for m in medicines if m.overall_impact == "NEGATIVE"]
        if negative_medicines:
            top = sorted(negative_medicines, key=lambda m: sum(1 for m2 in m.metrics if m2.direction == "worsened"), reverse=True)[:3]
            names = ", ".join(m.medicine_name for m in top)
            insights.append(f"Medicines with greatest impact: {names}")

        # Cost impact
        cost_metric = next((m for m in network.metrics if m.metric == ComparisonMetric.ESTIMATED_COST), None)
        if cost_metric and cost_metric.direction == "worsened":
            insights.append(f"Estimated cost increased by {cost_metric.relative_change_pct:.1f}% (${cost_metric.absolute_change:,.0f})")

        # Transfer burden
        transfer_metric = next((m for m in network.metrics if m.metric == ComparisonMetric.TRANSFERS_NEEDED), None)
        if transfer_metric and transfer_metric.direction == "worsened":
            insights.append(f"Transfer burden increased by {transfer_metric.absolute_change:.0f} transfers")

        return insights

    def _generate_recommendations(
        self,
        network: NetworkComparison,
        hospitals: List[HospitalComparison],
    ) -> List[str]:
        """Generate recommended actions"""
        recommendations = []

        # Critical hospitals
        critical = [h for h in hospitals if h.overall_impact == "NEGATIVE" and any(m.metric == ComparisonMetric.SHORTAGE_EVENTS and m.direction == "worsened" for m in h.metrics)]
        if critical:
            names = ", ".join(h.hospital_name for h in critical[:3])
            recommendations.append(f"PRIORITY: Immediate redistribution to {names}")

        # Cost escalation
        cost_metric = next((m for m in network.metrics if m.metric == ComparisonMetric.ESTIMATED_COST), None)
        if cost_metric and cost_metric.relative_change_pct > 50:
            recommendations.append("EMERGENCY: Activate alternative suppliers and bulk procurement to control costs")

        # Transfer network stress
        transfer_metric = next((m for m in network.metrics if m.metric == ComparisonMetric.TRANSFERS_NEEDED), None)
        if transfer_metric and transfer_metric.absolute_change > 10:
            recommendations.append("Logistics team: Pre-position transport resources for increased transfer volume")

        # Expiry waste
        if any(h.overall_impact == "NEGATIVE" for h in hospitals if any(m.metric == ComparisonMetric.EXPIRY_WASTE and m.direction == "worsened" for m in h.metrics)):
            recommendations.append("Expiry management: Accelerate FEFO consumption and redistribute near-expiry batches")

        if not recommendations:
            recommendations.append("Monitor: No immediate actions required. Continue standard operations.")

        return recommendations

    def _assess_stability(self, stats: Dict) -> Dict[str, str]:
        """Assess stability across multiple runs"""
        stability = {}
        for metric, data in stats.items():
            cv = data["stdev"] / data["mean"] if data["mean"] != 0 else float('inf')
            if cv < 0.1:
                stability[metric] = "STABLE"
            elif cv < 0.3:
                stability[metric] = "MODERATE"
            else:
                stability[metric] = "UNSTABLE"
        return stability

    def _stability_conclusion(self, stability: Dict[str, str]) -> str:
        """Generate conclusion about run stability"""
        unstable = sum(1 for v in stability.values() if v == "UNSTABLE")
        moderate = sum(1 for v in stability.values() if v == "MODERATE")
        stable = sum(1 for v in stability.values() if v == "STABLE")

        if unstable > 0:
            return f"Results show VARIABILITY: {unstable} metrics unstable. Consider more runs or parameter refinement."
        elif moderate > 2:
            return f"Results show MODERATE variability: {moderate} metrics with moderate variation."
        else:
            return f"Results are STABLE: {stable} metrics with low variation. Simulation is deterministic."


# Convenience function for quick comparison
async def compare_scenario_impact(
    baseline_result: Dict,
    scenario_result: Dict,
    scenario_id: UUID,
    scenario_name: str,
) -> SimulationComparisonResult:
    """Quick comparison function"""
    comparator = SimulationComparison()
    return comparator.compare_with_baseline(
        baseline_result,
        scenario_result,
        scenario_id,
        scenario_name,
    )