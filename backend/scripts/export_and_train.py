"""
Export complete seeded dataset from medichain_dev.db, compute hospital-pharmacy
stockout predictions, train Demand Forecast (Ridge Regression) and Stockout
Classifier (L2 Logistic Regression) models, and embed artifacts into:
  1. data/sample/medichain_seeded_data.json
  2. data/sample/hospital_pharmacy_stockout_report.csv
  3. backend/app/ai/trained_models/medichain_trained_model.json
  4. frontend/src/data/embeddedSeedData.json
"""

from __future__ import annotations

import csv
import json
import math
import sqlite3
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "backend" / "medichain_dev.db"
SAMPLE_DIR = ROOT / "data" / "sample"
MODEL_DIR = ROOT / "backend" / "app" / "ai" / "trained_models"
FRONTEND_DATA_DIR = ROOT / "frontend" / "src" / "data"

SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_DATA_DIR.mkdir(parents=True, exist_ok=True)


def fit_ridge_regression(X: np.ndarray, y: np.ndarray, alpha: float = 1.0):
    mean = X.mean(axis=0)
    std = np.where(X.std(axis=0) < 1e-8, 1.0, X.std(axis=0))
    Xs = (X - mean) / std
    Xb = np.column_stack([np.ones(len(Xs)), Xs])
    reg = alpha * np.eye(Xb.shape[1])
    reg[0, 0] = 0.0
    weights = np.linalg.solve(Xb.T @ Xb + reg, Xb.T @ y)
    return weights, mean, std


def predict_linear(X: np.ndarray, weights: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    Xs = (X - mean) / std
    Xb = np.column_stack([np.ones(len(Xs)), Xs])
    return np.maximum(0.0, Xb @ weights)


def sigmoid(z: np.ndarray) -> np.ndarray:
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


def fit_logistic_regression(
    X: np.ndarray,
    y: np.ndarray,
    lr: float = 0.15,
    epochs: int = 800,
    l2: float = 0.01,
):
    mean = X.mean(axis=0)
    std = np.where(X.std(axis=0) < 1e-8, 1.0, X.std(axis=0))
    Xs = (X - mean) / std
    Xb = np.column_stack([np.ones(len(Xs)), Xs])
    w = np.zeros(Xb.shape[1], dtype=float)
    n = float(len(y))
    for _ in range(epochs):
        preds = sigmoid(Xb @ w)
        grad = (Xb.T @ (preds - y)) / n
        reg = np.r_[0.0, l2 * w[1:]]
        w -= lr * (grad + reg)
    return w, mean, std


def main():
    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found at {DB_PATH}")

    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row

    hospitals = [dict(r) for r in conn.execute("SELECT * FROM hospitals ORDER BY name").fetchall()]
    medicines = [dict(r) for r in conn.execute("SELECT * FROM medicines ORDER BY generic_name").fetchall()]
    suppliers = [dict(r) for r in conn.execute("SELECT * FROM suppliers ORDER BY name").fetchall()]
    batches = [dict(r) for r in conn.execute("SELECT * FROM inventory_batches ORDER BY expiry_date ASC").fetchall()]
    consumptions = [dict(r) for r in conn.execute("SELECT * FROM consumption ORDER BY consumption_date ASC").fetchall()]
    movements = [dict(r) for r in conn.execute("SELECT * FROM stock_movements ORDER BY created_at DESC LIMIT 25").fetchall()]
    transfers = [dict(r) for r in conn.execute("SELECT * FROM transfers ORDER BY requested_at DESC").fetchall()]
    transfer_items = [dict(r) for r in conn.execute("SELECT * FROM transfer_items").fetchall()]
    procurements = [dict(r) for r in conn.execute("SELECT * FROM procurement ORDER BY created_at DESC").fetchall()]
    simulations = [dict(r) for r in conn.execute("SELECT * FROM simulations ORDER BY created_at DESC").fetchall()]
    alerts = [dict(r) for r in conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()]

    hosp_by_id = {h["id"]: h for h in hospitals}
    med_by_id = {m["id"]: m for m in medicines}
    sup_by_id = {s["id"]: s for s in suppliers}

    today = date.today()

    # Build consumption DataFrame
    cons_df = pd.DataFrame(consumptions)
    cons_df["consumption_date"] = pd.to_datetime(cons_df["consumption_date"]).dt.date
    latest_cons_date = cons_df["consumption_date"].max() if not cons_df.empty else today

    # Aggregate daily consumption per (hospital_id, medicine_id, date)
    daily_hm = (
        cons_df.groupby(["hospital_id", "medicine_id", "consumption_date"])["quantity"]
        .sum()
        .reset_index()
    )

    # Aggregate inventory per (hospital_id, medicine_id)
    inv_map = defaultdict(list)
    for b in batches:
        if b.get("deleted_at") is None and b.get("is_active", 1):
            inv_map[(b["hospital_id"], b["medicine_id"])].append(b)

    # Compute avg daily demand per (hospital_id, medicine_id) over last 30 days of history
    cutoff_30 = latest_cons_date - timedelta(days=30)
    recent_30 = daily_hm[daily_hm["consumption_date"] >= cutoff_30]
    demand_30 = (
        recent_30.groupby(["hospital_id", "medicine_id"])["quantity"]
        .sum()
        .div(30.0)
        .to_dict()
    )

    # Helper: infer criticality & median unit_cost from medicine attributes & batches
    med_unit_costs = defaultdict(list)
    for b in batches:
        if b.get("unit_cost"):
            med_unit_costs[b["medicine_id"]].append(float(b["unit_cost"]))

    def get_criticality(m: dict) -> str:
        cat = str(m.get("category") or "").upper()
        if m.get("cold_chain") or cat in {"EMERGENCY", "CARDIAC", "ONCOLOGY", "INSULIN", "CRITICAL_CARE", "ANESTHETIC"}:
            return "CRITICAL"
        if cat in {"ANTIBIOTIC", "ANTIVIRAL", "RESPIRATORY", "SEDATIVE"} or str(m.get("controlled_schedule") or "NONE") != "NONE":
            return "HIGH"
        if cat in {"ANALGESIC", "ANTIDIABETIC", "ANTIHYPERTENSIVE"}:
            return "MEDIUM"
        return "LOW"

    def get_unit_cost(m: dict) -> float:
        costs = med_unit_costs.get(m["id"], [])
        return round(float(np.median(costs)), 2) if costs else 12.50
    # Build full Hospital Pharmacy Stockout Report rows
    stockout_rows = []
    for h in hospitals:
        for m in medicines:
            key = (h["id"], m["id"])
            h_batches = inv_map.get(key, [])
            on_hand = sum(int(b["quantity_on_hand"] or 0) for b in h_batches)
            reserved = sum(int(b["quantity_reserved"] or 0) for b in h_batches)
            available = max(0, on_hand - reserved)

            expiries = [date.fromisoformat(str(b["expiry_date"])[:10]) for b in h_batches if b.get("expiry_date")]
            nearest_expiry = min(expiries).isoformat() if expiries else None
            days_to_expiry = (min(expiries) - today).days if expiries else None

            avg_daily = round(float(demand_30.get(key, 0.0)), 2)
            # Default safety stock = 7 days demand or 10 units
            safety_stock = max(10, int(round(avg_daily * 7)))

            if avg_daily > 0:
                dos = round(available / avg_daily, 1)
            else:
                dos = 999.0 if available > 0 else 0.0

            will_stockout_7d = bool(avg_daily > 0 and dos < 7.0) or available == 0
            will_stockout_14d = bool(avg_daily > 0 and dos < 14.0) or available == 0
            will_stockout_30d = bool(avg_daily > 0 and dos < 30.0) or available == 0

            if available == 0 or dos < 3:
                risk_score = 95 if avg_daily > 0 else 82
                risk_level = "CRITICAL"
            elif dos < 7:
                risk_score = 84
                risk_level = "CRITICAL"
            elif dos < 14:
                risk_score = 65
                risk_level = "HIGH"
            elif dos < 25:
                risk_score = 45
                risk_level = "MEDIUM"
            else:
                risk_score = 15
                risk_level = "LOW"

            stockout_date = None
            if available == 0:
                stockout_date = today.isoformat()
            elif avg_daily > 0 and dos <= 90:
                stockout_date = (today + timedelta(days=int(dos))).isoformat()

            recommended_action = (
                "EMERGENCY_TRANSFER_OR_PROCURE"
                if risk_level == "CRITICAL"
                else "INITIATE_REDISTRIBUTION"
                if risk_level == "HIGH"
                else "MONITOR_REORDER_POINT"
                if risk_level == "MEDIUM"
                else "HEALTHY_BUFFER"
            )
            m_crit = get_criticality(m)
            m_cost = get_unit_cost(m)

            stockout_rows.append(
                {
                    "hospital_id": h["id"],
                    "hospital_name": h["name"],
                    "hospital_type": h["hospital_type"],
                    "bed_capacity": h["bed_capacity"],
                    "medicine_id": m["id"],
                    "medicine_name": f"{m['generic_name']} {m['strength']}",
                    "generic_name": m["generic_name"],
                    "category": m["category"],
                    "criticality": m_crit,
                    "batch_count": len(h_batches),
                    "quantity_on_hand": on_hand,
                    "quantity_reserved": reserved,
                    "available_quantity": available,
                    "unit_cost": m_cost,
                    "inventory_value": round(sum(int(b["quantity_on_hand"] or 0) * float(b.get("unit_cost") or m_cost) for b in h_batches), 2),
                    "avg_daily_demand": avg_daily,
                    "safety_stock": safety_stock,
                    "days_of_supply": dos,
                    "nearest_expiry_date": nearest_expiry,
                    "days_until_expiry": days_to_expiry,
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "will_stockout_in_7_days": will_stockout_7d,
                    "will_stockout_in_14_days": will_stockout_14d,
                    "will_stockout_in_30_days": will_stockout_30d,
                    "predicted_stockout_date": stockout_date,
                    "recommended_action": recommended_action,
                }
            )

    # Sort stockout rows highest risk first
    stockout_rows.sort(key=lambda r: (-r["risk_score"], r["days_of_supply"], r["hospital_name"]))

    # Write flat CSV report for user inspection
    csv_path = SAMPLE_DIR / "hospital_pharmacy_stockout_report.csv"
    csv_fields = [
        "hospital_name",
        "hospital_type",
        "bed_capacity",
        "medicine_name",
        "category",
        "criticality",
        "batch_count",
        "quantity_on_hand",
        "quantity_reserved",
        "available_quantity",
        "avg_daily_demand",
        "safety_stock",
        "days_of_supply",
        "nearest_expiry_date",
        "days_until_expiry",
        "risk_score",
        "risk_level",
        "will_stockout_in_7_days",
        "will_stockout_in_14_days",
        "will_stockout_in_30_days",
        "predicted_stockout_date",
        "recommended_action",
        "inventory_value",
    ]
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for row in stockout_rows:
            writer.writerow({k: row[k] for k in csv_fields})

    # -------------------------------------------------------------------------
    # Train ML Model 1: Demand Forecast Regressor (NumPy Ridge Regression)
    # -------------------------------------------------------------------------
    demand_features = []
    demand_targets = []
    stockout_features = []
    stockout_labels = []

    crit_map = {"CRITICAL": 4.0, "HIGH": 3.0, "MEDIUM": 2.0, "LOW": 1.0}
    avail_lookup = {(r["hospital_id"], r["medicine_id"]): r["available_quantity"] for r in stockout_rows}

    for (hid, mid), group in daily_hm.groupby(["hospital_id", "medicine_id"]):
        g = group.sort_values("consumption_date")
        qty = g["quantity"].to_numpy(dtype=float)
        dates = g["consumption_date"].to_list()
        if len(qty) < 16:
            continue

        beds = float(hosp_by_id.get(hid, {}).get("bed_capacity", 300))
        med_obj = med_by_id.get(mid, {})
        crit = crit_map.get(get_criticality(med_obj), 2.0)
        cur_avail = float(avail_lookup.get((hid, mid), 0))

        for i in range(14, len(qty)):
            lag1 = qty[i - 1]
            lag3 = qty[i - 3]
            lag7 = qty[i - 7]
            roll7 = float(np.mean(qty[i - 7 : i]))
            roll14 = float(np.mean(qty[i - 14 : i]))
            roll7_std = float(np.std(qty[i - 7 : i]))
            dow = dates[i].weekday()
            dow_sin = math.sin(2.0 * math.pi * dow / 7.0)
            dow_cos = math.cos(2.0 * math.pi * dow / 7.0)

            demand_features.append(
                [lag1, lag3, lag7, roll7, roll14, roll7_std, dow_sin, dow_cos, beds / 100.0, crit]
            )
            demand_targets.append(qty[i])

            # Stockout sample: 7-day rolling future demand vs simulated remaining buffer
            if i + 7 <= len(qty):
                future_7d = float(np.sum(qty[i : i + 7]))
                # Simulate realistic stock snapshot around median buffer scale
                sim_stock = max(0.0, cur_avail if i == len(qty) - 7 else roll7 * (2.0 + (i % 12)))
                dos_est = sim_stock / max(roll7, 0.25)
                will_stockout = 1.0 if sim_stock < future_7d else 0.0
                stockout_features.append(
                    [math.log1p(sim_stock), roll7, roll14, roll7_std, dos_est, beds / 100.0, crit]
                )
                stockout_labels.append(will_stockout)

    X_dem = np.array(demand_features, dtype=float)
    y_dem = np.array(demand_targets, dtype=float)
    split_d = max(1, int(len(X_dem) * 0.8))
    w_dem, mean_dem, std_dem = fit_ridge_regression(X_dem[:split_d], y_dem[:split_d], alpha=5.0)
    preds_val = predict_linear(X_dem[split_d:], w_dem, mean_dem, std_dem)
    y_val = y_dem[split_d:]
    dem_mae = float(np.mean(np.abs(preds_val - y_val)))
    dem_rmse = float(np.sqrt(np.mean((preds_val - y_val) ** 2)))
    ss_res = float(np.sum((y_val - preds_val) ** 2))
    ss_tot = float(np.sum((y_val - np.mean(y_val)) ** 2)) + 1e-8
    dem_r2 = float(1.0 - ss_res / ss_tot)

    # Retrain on full demand dataset for production weights
    w_dem_full, mean_dem_full, std_dem_full = fit_ridge_regression(X_dem, y_dem, alpha=5.0)

    # Stockout Classifier
    X_stk = np.array(stockout_features, dtype=float)
    y_stk = np.array(stockout_labels, dtype=float)
    split_s = max(1, int(len(X_stk) * 0.8))
    w_stk, mean_stk, std_stk = fit_logistic_regression(X_stk[:split_s], y_stk[:split_s], lr=0.2, epochs=900, l2=0.01)
    Xs_val = (X_stk[split_s:] - mean_stk) / std_stk
    probs_val = sigmoid(np.column_stack([np.ones(len(Xs_val)), Xs_val]) @ w_stk)
    pred_cls = (probs_val >= 0.5).astype(float)
    y_sval = y_stk[split_s:]
    stk_acc = float(np.mean(pred_cls == y_sval)) if len(y_sval) else 0.0

    w_stk_full, mean_stk_full, std_stk_full = fit_logistic_regression(X_stk, y_stk, lr=0.2, epochs=900, l2=0.01)

    trained_model_payload = {
        "model_version": "1.0.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "training_source": "backend/medichain_dev.db",
        "dataset_stats": {
            "hospitals": len(hospitals),
            "medicines": len(medicines),
            "suppliers": len(suppliers),
            "inventory_batches": len(batches),
            "consumption_records": len(consumptions),
            "demand_training_samples": int(len(X_dem)),
            "stockout_training_samples": int(len(X_stk)),
        },
        "demand_regressor": {
            "algorithm": "RidgeRegression (L2 Regularized OLS)",
            "alpha": 5.0,
            "feature_names": [
                "lag1",
                "lag3",
                "lag7",
                "rolling_7d_mean",
                "rolling_14d_mean",
                "rolling_7d_std",
                "dow_sin",
                "dow_cos",
                "hospital_beds_hundreds",
                "criticality_weight",
            ],
            "weights": [float(v) for v in w_dem_full],
            "scaler_mean": [float(v) for v in mean_dem_full],
            "scaler_std": [float(v) for v in std_dem_full],
            "validation_metrics": {
                "mae": round(dem_mae, 4),
                "rmse": round(dem_rmse, 4),
                "r2": round(dem_r2, 4),
            },
        },
        "stockout_classifier": {
            "algorithm": "LogisticRegression (L2 Regularized 7-Day Stockout Probability)",
            "feature_names": [
                "log1p_available_stock",
                "rolling_7d_mean",
                "rolling_14d_mean",
                "rolling_7d_std",
                "days_of_supply",
                "hospital_beds_hundreds",
                "criticality_weight",
            ],
            "weights": [float(v) for v in w_stk_full],
            "scaler_mean": [float(v) for v in mean_stk_full],
            "scaler_std": [float(v) for v in std_stk_full],
            "validation_metrics": {
                "accuracy": round(stk_acc, 4),
            },
        },
    }

    trained_model_path = MODEL_DIR / "medichain_trained_model.json"
    trained_model_path.write_text(json.dumps(trained_model_payload, indent=2), encoding="utf-8")

    # -------------------------------------------------------------------------
    # Build Complete Seeded Snapshot JSON (for Data File + Website Embedding)
    # -------------------------------------------------------------------------
    # Daily consumption trend last 30 days
    trend_30 = (
        recent_30.groupby("consumption_date")["quantity"]
        .sum()
        .reset_index()
        .sort_values("consumption_date")
    )
    consumption_trend = [
        {"date": d.isoformat(), "consumption": int(q), "quantity": int(q)}
        for d, q in zip(trend_30["consumption_date"], trend_30["quantity"])
    ]

    # Build top consumed medicines
    top_meds_df = (
        recent_30.groupby("medicine_id")["quantity"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )
    top_medicines = [
        {
            "medicine_id": mid,
            "name": f"{med_by_id[mid]['generic_name']} {med_by_id[mid]['strength']}",
            "quantity": int(qty),
        }
        for mid, qty in top_meds_df.items()
        if mid in med_by_id
    ]

    # Build per-hospital summary for frontend & export
    hospital_summaries = []
    for h in hospitals:
        h_rows = [r for r in stockout_rows if r["hospital_id"] == h["id"]]
        crit_cnt = sum(1 for r in h_rows if r["risk_level"] == "CRITICAL")
        high_cnt = sum(1 for r in h_rows if r["risk_level"] == "HIGH")
        exp_30 = sum(
            1
            for b in batches
            if b["hospital_id"] == h["id"]
            and b.get("expiry_date")
            and today <= date.fromisoformat(str(b["expiry_date"])[:10]) <= today + timedelta(days=30)
        )
        hospital_summaries.append(
            {
                "id": h["id"],
                "name": h["name"],
                "hospital_type": h["hospital_type"],
                "address": h["address"],
                "latitude": h["latitude"],
                "longitude": h["longitude"],
                "contact_phone": h.get("contact_phone"),
                "contact_email": h.get("contact_email"),
                "bed_capacity": h["bed_capacity"],
                "departments": json.loads(h["departments"]) if isinstance(h["departments"], str) else (h.get("departments") or []),
                "is_active": bool(h.get("is_active", 1)),
                "status": "critical" if crit_cnt > 0 else "warning" if high_cnt > 0 else "normal",
                "total_batches": sum(r["batch_count"] for r in h_rows),
                "total_units": sum(r["quantity_on_hand"] for r in h_rows),
                "total_available": sum(r["available_quantity"] for r in h_rows),
                "total_value": round(sum(r["inventory_value"] for r in h_rows), 2),
                "critical_stockouts": crit_cnt,
                "high_risk_count": high_cnt,
                "expiring_30_days": exp_30,
            }
        )

    batches_enriched = []
    for b in batches:
        h = hosp_by_id.get(b["hospital_id"], {})
        m = med_by_id.get(b["medicine_id"], {})
        s = sup_by_id.get(b.get("supplier_id"), {})
        on_hand = int(b.get("quantity_on_hand") or 0)
        reserved = int(b.get("quantity_reserved") or 0)
        exp_str = str(b.get("expiry_date") or "")[:10]
        days_left = (date.fromisoformat(exp_str) - today).days if exp_str else 365
        batches_enriched.append(
            {
                "id": b["id"],
                "hospital_id": b["hospital_id"],
                "hospital_name": h.get("name", "Unknown"),
                "medicine_id": b["medicine_id"],
                "medicine_name": f"{m.get('generic_name', 'Unknown')} {m.get('strength', '')}".strip(),
                "category": m.get("category", "GENERAL"),
                "supplier_name": s.get("name", "Standard Pharma"),
                "batch_number": b["batch_number"],
                "quantity_on_hand": on_hand,
                "quantity_reserved": reserved,
                "available_quantity": max(0, on_hand - reserved),
                "unit_cost": float(b.get("unit_cost") or m.get("unit_cost") or 0),
                "expiry_date": exp_str,
                "days_until_expiry": days_left,
                "is_active": bool(b.get("is_active", 1)),
            }
        )

    critical_stockouts = [r for r in stockout_rows if r["risk_level"] == "CRITICAL"]
    high_stockouts = [r for r in stockout_rows if r["risk_level"] == "HIGH"]

    full_snapshot = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_metrics": {
            "demand_regressor": trained_model_payload["demand_regressor"]["validation_metrics"],
            "stockout_classifier": trained_model_payload["stockout_classifier"]["validation_metrics"],
            "training_samples": trained_model_payload["dataset_stats"],
        },
        "summary": {
            "total_hospitals": len(hospitals),
            "total_medicines": len(medicines),
            "total_suppliers": len(suppliers),
            "total_batches": len(batches),
            "total_units": sum(b["quantity_on_hand"] for b in batches_enriched),
            "total_available": sum(b["available_quantity"] for b in batches_enriched),
            "total_value": round(sum(b["quantity_on_hand"] * b["unit_cost"] for b in batches_enriched), 2),
            "critical_stockout_items": len(critical_stockouts),
            "high_risk_items": len(high_stockouts),
            "expiring_30_days": sum(1 for b in batches_enriched if 0 <= b["days_until_expiry"] <= 30),
            "expiring_90_days": sum(1 for b in batches_enriched if 0 <= b["days_until_expiry"] <= 90),
        },
        "hospitals": hospital_summaries,
        "medicines": [
            {
                "id": m["id"],
                "generic_name": m["generic_name"],
                "brand_name": m.get("brand_name"),
                "category": m["category"],
                "form": m.get("form", "TABLET"),
                "strength": m["strength"],
                "route": m.get("route", "ORAL"),
                "criticality": get_criticality(m),
                "unit_cost": get_unit_cost(m),
                "cold_chain": bool(m.get("cold_chain", 0)),
                "is_active": bool(m.get("is_active", 1)),
            }
            for m in medicines
        ],
        "suppliers": suppliers,
        "stockout_predictions": stockout_rows,
        "will_stockout_soon": critical_stockouts + high_stockouts,
        "inventory_batches": batches_enriched,
        "consumption_trend": consumption_trend,
        "top_consumed_medicines": top_medicines,
        "recent_movements": [
            {
                "id": mv["id"],
                "type": "transfer" if "TRANSFER" in str(mv.get("movement_type", "")) else "inventory",
                "message": f"{str(mv.get('movement_type', 'ADJUSTMENT')).replace('_', ' ').title()}: {abs(int(mv.get('quantity') or 0))} units",
                "time": mv.get("created_at"),
            }
            for mv in movements
        ],
        "transfers": transfers,
        "procurements": procurements,
        "alerts": alerts,
    }

    sample_json_path = SAMPLE_DIR / "medichain_seeded_data.json"
    sample_json_path.write_text(json.dumps(full_snapshot, indent=2, default=str), encoding="utf-8")

    # Compact frontend embedded snapshot (caps raw batches array at 200 representative rows + keeps all hospitals, medicines, stockouts, summaries)
    frontend_snapshot = {
        **full_snapshot,
        "inventory_batches": batches_enriched[:250],
    }
    frontend_json_path = FRONTEND_DATA_DIR / "embeddedSeedData.json"
    frontend_json_path.write_text(json.dumps(frontend_snapshot, default=str), encoding="utf-8")

    print("Export & ML training complete:")
    print(f" - Sample JSON:   {sample_json_path}")
    print(f" - Stockout CSV:  {csv_path} ({len(stockout_rows)} hospital-medicine rows)")
    print(f" - Trained Model: {trained_model_path}")
    print(f" - Frontend Data: {frontend_json_path}")
    print(f" - Demand ML MAE: {dem_mae:.3f}, RMSE: {dem_rmse:.3f}, R2: {dem_r2:.3f}")
    print(f" - Stockout ML Acc: {stk_acc:.3f}")
    print(f" - Critical stockout items: {len(critical_stockouts)}, High risk: {len(high_stockouts)}")


if __name__ == "__main__":
    main()
