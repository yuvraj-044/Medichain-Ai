# MediChain AI — Demo Accounts & Scenarios Guide

> **Important Security Notice:** All accounts, hospitals, batches, and consumption records listed here are **simulated demonstration data** intended strictly for local development, testing, and product walkthroughs. Never expose or seed default demo passwords into a production environment.

---

## 1. Demo Roles & Accounts Table

| Role | Display Title | Login Email | Assigned Scope | Local Dev Default Password | Password Env Var (`DEMO_PASSWORD_*`) |
|---|---|---|---|---|---|
| `SUPER_ADMIN` | System Administrator | `superadmin@medichain.ai` | Full platform, hospitals, users, analytics | `superadmin123` | `DEMO_PASSWORD_SYSTEM_ADMIN` |
| `NETWORK_ADMIN` | Network Coordinator | `networkadmin@medichain.ai` | Network transfers, approvals, procurement, simulations | `networkadmin123` | `DEMO_PASSWORD_NETWORK_ADMIN` |
| `HOSPITAL_MANAGER` | Hospital Administrator | `hospitalmgr@medichain.ai` | **City General Hospital** — inventory, shortage alerts, outgoing approvals | `hospitalmgr123` | `DEMO_PASSWORD_HOSPITAL_ADMIN` |
| `PHARMACY_STAFF` | Inventory Manager | `pharmacist@medichain.ai` | **City General Hospital** — batches, dispensing usage, transfer receipt | `pharmacist123` | `DEMO_PASSWORD_INVENTORY_MANAGER` |
| `PROCUREMENT_OFFICER` | Procurement Officer | `procurement@medichain.ai` | **City General Hospital** — suppliers, EOQ purchase plans, Buy vs Transfer | `procurement123` | `DEMO_PASSWORD_PROCUREMENT_OFFICER` |
| `VIEWER` | Clinical Viewer | `viewer@medichain.ai` | **City General Hospital** — read-only overview, expiry, predictions, reports | `viewer123` | `DEMO_PASSWORD_VIEWER` |

*(Frontend 1-click demo buttons on `/login` render only in Vite dev mode or when `VITE_ENABLE_DEMO_PANEL=true`, reading custom `VITE_DEMO_PASSWORD_*` env variables when provided.)*

---

## 2. Seeding & Safe Demo Reset Commands

Run from `/Users/yuvii/MediChain-Ai/backend`:

### Idempotent Seed / Update (Preserves Real Users & Custom Records)
```bash
python3 scripts/seed_demo.py
```

### Clean Demo Reset (Resets Only `[DEMO]` Records & `@medichain.ai` Accounts)
```bash
python3 scripts/seed_demo.py --reset-demo
```

### Custom Passwords & Optional Supabase Auth Provisioning
```bash
export DEMO_PASSWORD_SYSTEM_ADMIN="YourStrongPass1!"
export DEMO_PASSWORD_HOSPITAL_ADMIN="YourStrongPass2!"
export DEMO_PASSWORD_INVENTORY_MANAGER="YourStrongPass3!"
export DEMO_PASSWORD_PROCUREMENT_OFFICER="YourStrongPass4!"
python3 scripts/seed_demo.py --reset-demo --sync-supabase
```

---

## 3. Built-In Demonstration Scenarios

1. **Scenario 1 — Medicine Shortage & Safe Redistribution**:
   - **City General Hospital** holds critical low stock (`DEMO-SC1-INS-LOW`: `12` units of `Insulin Glargine 100IU/ml`, ~6–7 units/day demand).
   - **Metro Medical Center** holds `480` units (`DEMO-SC1-INS-SURPLUS`), maintaining a 7-day protected safety buffer while offering transferable surplus.
   - **Pending Approval Transfer**: A `PENDING_APPROVAL` transfer of `120` units of `Amoxicillin 500mg` from **City General Hospital** to **Riverside Community Hospital** is queued so `hospitalmgr@medichain.ai` can approve, dispatch, and test full/partial receipt.
2. **Scenario 2 — Expiry Prevention**:
   - **City General Hospital** (`DEMO-SC2-EXP-12D`, `140` units expiring in 12 days) and **Metro Medical Center** (`DEMO-SC2-EXP-24D`, `220` units expiring in 24 days) hold expiring `Ceftriaxone 1g`.
   - `DEMO-SC2-EXPIRED` (expired 5 days ago) demonstrates quarantine flagging and verifies expired batches are blocked from transfer.
3. **Scenario 3 — Emergency Demand Simulation**:
   - Navigate to **What-If Simulator** (`/simulator`) as `superadmin@medichain.ai`, `networkadmin@medichain.ai`, or `hospitalmgr@medichain.ai`, run `Sustained Demand Increase (Pandemic Wave)` or custom surge tests, and confirm live `inventory_batches` remain untouched.
