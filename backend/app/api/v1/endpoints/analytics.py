"""
Analytics & Reporting API Endpoints

Provides real-time aggregated metrics, consumption trends, inventory valuation,
financial analytics, network connections, and CSV data export.
"""

import csv
import io
from datetime import date, timedelta
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user, get_db, enforce_hospital_access
from app.models.alert import Alert, AlertStatus
from app.models.hospital import Hospital
from app.models.inventory import Consumption, InventoryBatch, StockMovement
from app.models.medicine import Medicine
from app.models.procurement import Procurement
from app.models.transfer import Transfer, TransferStatus
from app.models.user import User

router = APIRouter()


class ExportRequest(BaseModel):
    report_type: str = "inventory"  # inventory, consumption, transfers, expiry
    hospital_id: Optional[UUID] = None
    days: int = 30


@router.get("/dashboard")
async def get_dashboard_analytics(
    days: int = Query(30, ge=7, le=365),
    hospital_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    scoped_hospital_id = enforce_hospital_access(current_user, hospital_id)
    today = date.today()
    start_date = today - timedelta(days=days)

    total_hospitals = await db.scalar(
        select(func.count()).where(Hospital.deleted_at.is_(None), Hospital.is_active.is_(True))
    ) or 0
    total_medicines = await db.scalar(
        select(func.count()).where(Medicine.deleted_at.is_(None), Medicine.is_active.is_(True))
    ) or 0

    batch_query = select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None))
    if scoped_hospital_id:
        batch_query = batch_query.where(InventoryBatch.hospital_id == scoped_hospital_id)
    batches = (await db.execute(batch_query)).scalars().all()

    total_batches = len(batches)
    total_units = sum(b.quantity_on_hand or 0 for b in batches)
    total_available = sum(max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0)) for b in batches)
    total_value = sum((b.quantity_on_hand or 0) * float(b.unit_cost or 0) for b in batches)
    expiring_30 = sum(1 for b in batches if today <= b.expiry_date <= today + timedelta(days=30))
    expiring_value = sum(
        (b.quantity_on_hand or 0) * float(b.unit_cost or 0)
        for b in batches
        if b.expiry_date <= today + timedelta(days=30)
    )

    cons_query = select(Consumption).where(Consumption.consumption_date >= start_date)
    if scoped_hospital_id:
        cons_query = cons_query.where(Consumption.hospital_id == scoped_hospital_id)
    consumptions = (await db.execute(cons_query)).scalars().all()

    daily_map = {}
    for i in range(days):
        d = (start_date + timedelta(days=i + 1)).isoformat()
        daily_map[d] = 0
    for c in consumptions:
        d = c.consumption_date.isoformat()
        if d in daily_map:
            daily_map[d] += c.quantity or 0

    trend = [{"date": d, "consumption": qty} for d, qty in sorted(daily_map.items())]
    total_consumption = sum(c.quantity or 0 for c in consumptions)

    # Active transfers & recent movements
    active_transfers = await db.scalar(
        select(func.count()).where(
            Transfer.deleted_at.is_(None),
            Transfer.status.in_([
                TransferStatus.PENDING_APPROVAL,
                TransferStatus.APPROVED,
                TransferStatus.DISPATCHED,
                TransferStatus.IN_TRANSIT,
            ]),
        )
    ) or 0

    completed_transfers = await db.scalar(
        select(func.count()).where(
            Transfer.deleted_at.is_(None),
            Transfer.status == TransferStatus.RECEIVED,
        )
    ) or 0

    mv_res = await db.execute(
        select(StockMovement)
        .order_by(StockMovement.created_at.desc())
        .limit(8)
    )
    movements = mv_res.scalars().all()
    recent_activity = [
        {
            "id": str(m.id),
            "type": "transfer" if "TRANSFER" in m.movement_type.value else "inventory",
            "status": "completed" if m.quantity > 0 else "info",
            "message": f"{m.movement_type.value.replace('_', ' ').title()}: {abs(m.quantity)} units" + (f" ({m.notes})" if m.notes else ""),
            "time": m.created_at.isoformat() if m.created_at else "",
        }
        for m in movements
    ]

    pending_transfers = await db.scalar(
        select(func.count()).where(
            Transfer.deleted_at.is_(None),
            Transfer.status == TransferStatus.PENDING_APPROVAL,
        )
    ) or 0

    procurement_recommendations = await db.scalar(
        select(func.count()).where(Procurement.deleted_at.is_(None))
    ) or 0

    return {
        "network_overview": {
            "total_hospitals": total_hospitals,
            "total_medicines": total_medicines,
            "pending_transfers": pending_transfers,
            "active_transfers": active_transfers,
            "completed_transfers": completed_transfers,
            "procurement_recommendations": procurement_recommendations,
            "hospitals_change": 0,
            "medicines_change": 0,
        },
        "inventory": {
            "total_batches": total_batches,
            "total_units": total_units,
            "total_available": total_available,
            "total_value": round(total_value, 2),
            "expiring_30_days": expiring_30,
            "expiring_value": round(expiring_value, 2),
        },
        "consumption": {
            "total_consumption": total_consumption,
            "avg_daily": round(total_consumption / max(1, days), 1),
            "trend": trend,
        },
        "recent_activity": recent_activity,
    }


@router.get("/network-overview")
async def get_network_overview(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    hospitals = (
        await db.execute(select(Hospital).where(Hospital.deleted_at.is_(None), Hospital.is_active.is_(True)))
    ).scalars().all()
    batches = (
        await db.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))
    ).scalars().all()
    alerts = (
        await db.execute(select(Alert).where(Alert.deleted_at.is_(None), Alert.status == AlertStatus.ACTIVE))
    ).scalars().all()

    by_hosp_batches = {}
    for b in batches:
        by_hosp_batches.setdefault(b.hospital_id, []).append(b)
    by_hosp_alerts = {}
    for a in alerts:
        by_hosp_alerts[a.hospital_id] = by_hosp_alerts.get(a.hospital_id, 0) + 1

    today = date.today()
    hospital_rows = []
    for h in hospitals:
        h_batches = by_hosp_batches.get(h.id, [])
        units = sum(b.quantity_on_hand or 0 for b in h_batches)
        value = sum((b.quantity_on_hand or 0) * float(b.unit_cost or 0) for b in h_batches)
        expiring = sum(1 for b in h_batches if b.expiry_date <= today + timedelta(days=30))
        hospital_rows.append({
            "hospital_id": str(h.id),
            "name": h.name,
            "hospital_type": h.hospital_type,
            "bed_capacity": h.bed_capacity,
            "total_batches": len(h_batches),
            "total_units": units,
            "total_value": round(value, 2),
            "expiring_30_days": expiring,
            "active_alerts": by_hosp_alerts.get(h.id, 0),
        })

    return {
        "total_hospitals": len(hospitals),
        "total_beds": sum(h.bed_capacity or 0 for h in hospitals),
        "hospitals": hospital_rows,
    }


@router.get("/consumption")
async def get_consumption_analytics(
    days: int = Query(30, ge=7, le=365),
    granularity: str = Query("daily"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    since = date.today() - timedelta(days=days)
    consumptions = (
        await db.execute(select(Consumption).where(Consumption.consumption_date >= since))
    ).scalars().all()
    meds = {m.id: f"{m.generic_name} {m.strength}" for m in (await db.execute(select(Medicine))).scalars().all()}

    by_day = {}
    by_dept = {}
    by_med = {}
    for c in consumptions:
        key = c.consumption_date.isoformat()
        if granularity == "weekly":
            iso = c.consumption_date.isocalendar()
            key = f"{iso.year}-W{iso.week:02d}"
        elif granularity == "monthly":
            key = c.consumption_date.strftime("%Y-%m")
        by_day[key] = by_day.get(key, 0) + (c.quantity or 0)
        dept = c.department or "General"
        by_dept[dept] = by_dept.get(dept, 0) + (c.quantity or 0)
        mname = meds.get(c.medicine_id, "Unknown")
        by_med[mname] = by_med.get(mname, 0) + (c.quantity or 0)

    top_medicines = sorted(
        [{"name": k, "quantity": v} for k, v in by_med.items()],
        key=lambda x: x["quantity"],
        reverse=True,
    )[:10]

    return {
        "total_consumed": sum(c.quantity or 0 for c in consumptions),
        "trend": [{"date": k, "quantity": v} for k, v in sorted(by_day.items())],
        "by_department": [{"department": k, "quantity": v} for k, v in sorted(by_dept.items(), key=lambda x: -x[1])],
        "top_medicines": top_medicines,
    }


@router.get("/inventory")
async def get_inventory_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    batches = (
        await db.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))
    ).scalars().all()
    meds = {m.id: m for m in (await db.execute(select(Medicine))).scalars().all()}

    by_category = {}
    today = date.today()
    expiry_buckets = {"expired": 0, "0_30": 0, "31_60": 0, "61_90": 0, "90_plus": 0}

    for b in batches:
        med = meds.get(b.medicine_id)
        cat = med.category if med else "OTHER"
        by_category.setdefault(cat, {"category": cat, "units": 0, "value": 0.0, "batches": 0})
        by_category[cat]["units"] += b.quantity_on_hand or 0
        by_category[cat]["value"] += (b.quantity_on_hand or 0) * float(b.unit_cost or 0)
        by_category[cat]["batches"] += 1

        d_left = (b.expiry_date - today).days
        if d_left < 0:
            expiry_buckets["expired"] += 1
        elif d_left <= 30:
            expiry_buckets["0_30"] += 1
        elif d_left <= 60:
            expiry_buckets["31_60"] += 1
        elif d_left <= 90:
            expiry_buckets["61_90"] += 1
        else:
            expiry_buckets["90_plus"] += 1

    for v in by_category.values():
        v["value"] = round(v["value"], 2)

    return {
        "total_batches": len(batches),
        "total_units": sum(b.quantity_on_hand or 0 for b in batches),
        "by_category": sorted(by_category.values(), key=lambda x: -x["value"]),
        "expiry_distribution": [
            {"bucket": "Expired", "count": expiry_buckets["expired"]},
            {"bucket": "0-30d", "count": expiry_buckets["0_30"]},
            {"bucket": "31-60d", "count": expiry_buckets["31_60"]},
            {"bucket": "61-90d", "count": expiry_buckets["61_90"]},
            {"bucket": "90d+", "count": expiry_buckets["90_plus"]},
        ],
    }


@router.get("/financial")
async def get_financial_analytics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    batches = (
        await db.execute(select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None)))
    ).scalars().all()
    procurements = (
        await db.execute(select(Procurement).where(Procurement.deleted_at.is_(None)))
    ).scalars().all()

    today = date.today()
    total_inventory_value = sum((b.quantity_on_hand or 0) * float(b.unit_cost or 0) for b in batches)
    at_risk_value = sum(
        (b.quantity_on_hand or 0) * float(b.unit_cost or 0)
        for b in batches
        if b.expiry_date <= today + timedelta(days=30)
    )
    procurement_spend = sum(float(p.total_cost or 0) for p in procurements)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "expiring_at_risk_value": round(at_risk_value, 2),
        "procurement_committed_value": round(procurement_spend, 2),
        "active_purchase_orders": len(procurements),
    }


@router.get("/network-connections")
async def get_network_connections(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transfers = (
        await db.execute(select(Transfer).where(Transfer.deleted_at.is_(None)))
    ).scalars().all()
    return {
        "connections": [
            {
                "id": str(t.id),
                "from_hospital_id": str(t.from_hospital_id),
                "to_hospital_id": str(t.to_hospital_id),
                "status": t.status.value,
                "priority": t.priority.value,
            }
            for t in transfers
        ]
    }


@router.post("/export")
async def export_analytics_csv(
    payload: ExportRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    scoped_hospital_id = enforce_hospital_access(current_user, payload.hospital_id)
    output = io.StringIO()
    writer = csv.writer(output)
    today = date.today()

    if payload.report_type == "consumption":
        writer.writerow(["Date", "Hospital", "Medicine", "Department", "Quantity"])
        since = today - timedelta(days=payload.days)
        stmt = select(Consumption).where(Consumption.consumption_date >= since)
        if scoped_hospital_id:
            stmt = stmt.where(Consumption.hospital_id == scoped_hospital_id)
        rows = (await db.execute(stmt.limit(2000))).scalars().all()
        for r in rows:
            writer.writerow([
                r.consumption_date.isoformat(),
                r.hospital.name if r.hospital else str(r.hospital_id),
                r.medicine.generic_name if r.medicine else str(r.medicine_id),
                r.department or "General",
                r.quantity,
            ])
    elif payload.report_type == "expiry":
        writer.writerow(["Batch Number", "Hospital", "Medicine", "Available Qty", "Expiry Date", "Days Remaining", "Value At Risk"])
        cutoff = today + timedelta(days=payload.days or 90)
        stmt = select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None), InventoryBatch.expiry_date <= cutoff)
        if scoped_hospital_id:
            stmt = stmt.where(InventoryBatch.hospital_id == scoped_hospital_id)
        rows = (await db.execute(stmt.order_by(InventoryBatch.expiry_date.asc()).limit(2000))).scalars().all()
        for b in rows:
            avail = max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0))
            writer.writerow([
                b.batch_number,
                b.hospital.name if b.hospital else str(b.hospital_id),
                b.medicine.generic_name if b.medicine else str(b.medicine_id),
                avail,
                b.expiry_date.isoformat(),
                (b.expiry_date - today).days,
                round(avail * float(b.unit_cost or 0), 2),
            ])
    elif payload.report_type == "transfers":
        writer.writerow(["Transfer ID", "From Hospital", "To Hospital", "Status", "Priority", "Requested At", "Total Units"])
        stmt = select(Transfer).where(Transfer.deleted_at.is_(None)).order_by(Transfer.created_at.desc()).limit(2000)
        rows = (await db.execute(stmt)).scalars().all()
        for t in rows:
            if scoped_hospital_id and scoped_hospital_id not in (t.from_hospital_id, t.to_hospital_id):
                continue
            qty = sum(i.proposed_quantity for i in (t.items or []))
            writer.writerow([
                str(t.id),
                t.from_hospital.name if t.from_hospital else str(t.from_hospital_id),
                t.to_hospital.name if t.to_hospital else str(t.to_hospital_id),
                t.status.value,
                t.priority.value,
                t.requested_at.isoformat() if t.requested_at else "",
                qty,
            ])
    elif payload.report_type == "procurement":
        writer.writerow(["Order ID", "Hospital", "Medicine", "Supplier", "Suggested Qty", "Unit Cost", "Total Cost", "Status"])
        stmt = select(Procurement).where(Procurement.deleted_at.is_(None))
        if scoped_hospital_id:
            stmt = stmt.where(Procurement.hospital_id == scoped_hospital_id)
        rows = (await db.execute(stmt.limit(2000))).scalars().all()
        for p in rows:
            writer.writerow([
                str(p.id),
                p.hospital.name if p.hospital else str(p.hospital_id),
                p.medicine.generic_name if p.medicine else str(p.medicine_id),
                p.supplier.name if p.supplier else "Unassigned",
                p.suggested_quantity,
                float(p.unit_cost or 0),
                float(p.total_cost or 0),
                p.status.value if hasattr(p.status, "value") else str(p.status),
            ])
    elif payload.report_type == "stockout":
        writer.writerow(["Hospital", "Medicine", "Available Stock", "On Hand", "Reserved", "Risk Classification"])
        stmt = select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None))
        if scoped_hospital_id:
            stmt = stmt.where(InventoryBatch.hospital_id == scoped_hospital_id)
        rows = (await db.execute(stmt.limit(2000))).scalars().all()
        agg = {}
        for b in rows:
            k = (b.hospital_id, b.medicine_id)
            rec = agg.setdefault(k, {
                "h": b.hospital.name if b.hospital else str(b.hospital_id),
                "m": b.medicine.generic_name if b.medicine else str(b.medicine_id),
                "avail": 0, "on_hand": 0, "res": 0,
            })
            rec["on_hand"] += b.quantity_on_hand or 0
            rec["res"] += b.quantity_reserved or 0
            rec["avail"] += max(0, (b.quantity_on_hand or 0) - (b.quantity_reserved or 0))
        for rec in agg.values():
            lvl = "CRITICAL" if rec["avail"] < 30 else ("HIGH" if rec["avail"] < 80 else "LOW")
            writer.writerow([rec["h"], rec["m"], rec["avail"], rec["on_hand"], rec["res"], lvl])
    else:
        writer.writerow(["Batch Number", "Hospital", "Medicine", "On Hand", "Reserved", "Expiry Date", "Unit Cost"])
        stmt = select(InventoryBatch).where(InventoryBatch.deleted_at.is_(None))
        if scoped_hospital_id:
            stmt = stmt.where(InventoryBatch.hospital_id == scoped_hospital_id)
        rows = (await db.execute(stmt.limit(2000))).scalars().all()
        for b in rows:
            writer.writerow([
                b.batch_number,
                b.hospital.name if b.hospital else str(b.hospital_id),
                b.medicine.generic_name if b.medicine else str(b.medicine_id),
                b.quantity_on_hand,
                b.quantity_reserved,
                b.expiry_date.isoformat(),
                float(b.unit_cost or 0),
            ])

    output.seek(0)
    filename = f"medichain_{payload.report_type}_{today.isoformat()}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )
