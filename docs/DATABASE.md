# MediChain AI — Database Design & Schema Specification (Supabase PostgreSQL)

## 1. Overview

MediChain AI uses **Supabase PostgreSQL 15/16+** as its single primary relational database.

### Design Principles
- **Supabase Auth Identity Integration**: Domain users in `public.users` link 1:1 (`ON DELETE CASCADE`) to Supabase `auth.users(id)`. Passwords live exclusively in `auth.users`.
- **Single Authoritative Migrations**: **Alembic** (`backend/alembic/`) manages all schema DDL, constraints, indexes, SQL helper functions, and PostgreSQL RLS policies.
- **UUID Primary Keys**: All tables use `UUID` (`gen_random_uuid()` via `pgcrypto` / built-in PostgreSQL 15+ `gen_random_uuid()`).
- **Timezone-Aware Timestamps**: All temporal metadata uses `TIMESTAMPTZ` in UTC (`NOW()`).
- **PostgreSQL RLS Enabled Everywhere**: Every `public` table enables Row Level Security (see `docs/RLS_POLICIES.md`).
- **Batch-Level Concurrency Integrity**: Stock deductions, reservations, and inter-hospital transfer allocations run inside explicit PostgreSQL transactions using `SELECT ... FOR UPDATE` row-level locking ordered consistently (`ORDER BY expiry_date ASC, id ASC`).
- **Simulation Isolation**: `simulations` and `sim_inventory` are strictly isolated from production `inventory_batches`.

---

## 2. Database Connection Strategy

| Connection Target | Env Var | Mode | Used By |
|-------------------|---------|------|---------|
| **Pooled / Session Runtime URL** | `DATABASE_URL` | `postgresql+asyncpg://` via Supavisor (`:6543` transaction or `:5432` session) | FastAPI async SQLAlchemy engine (`pool_size`, `max_overflow`, `pool_pre_ping=True`, SSL required) |
| **Direct Migration URL** | `DIRECT_DATABASE_URL` | `postgresql+asyncpg://` direct host `:5432` | Alembic (`alembic upgrade head`), DDL, triggers, RLS setup |

> See `docs/SUPABASE.md` for Supavisor `statement_cache_size=0` requirements when using transaction mode.

---

## 3. Entity Relationship Overview

```
auth.users (Supabase Auth)
   │ 1:1 (id -> id)
   ▼
public.users ──────────────────┐
   │                           │
   │ N:1 (optional/required    │ created_by
   ▼  by role)                 ▼
hospitals ◄────────────── simulations ────< sim_inventory
   │
   ├──< inventory_batches >─── medicines ───< medicine_compatibility
   │          │                   │
   │          ├──< reservations   ├──< consumption
   │          └──< stock_movements│
   │                              ├──< procurement >── suppliers
   ├──< transfers >── transfer_items
   ├──< alerts
   ├──< import_jobs
   └──< audit_logs
```

---

## 4. Core Table Definitions

### 4.1 `users` (Linked 1:1 to `auth.users`)
```sql
CREATE TYPE user_role_enum AS ENUM (
    'SUPER_ADMIN',
    'NETWORK_ADMIN',
    'HOSPITAL_MANAGER',
    'PHARMACY_STAFF',
    'VIEWER'
);

CREATE TABLE public.users (
    id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(255) NOT NULL,
    role user_role_enum NOT NULL DEFAULT 'VIEWER',
    hospital_id UUID REFERENCES public.hospitals(id) ON DELETE SET NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_hospital_staff_requires_hospital CHECK (
        role IN ('SUPER_ADMIN', 'NETWORK_ADMIN', 'VIEWER')
        OR hospital_id IS NOT NULL
    )
);

CREATE INDEX idx_users_hospital_id ON public.users(hospital_id);
CREATE INDEX idx_users_role ON public.users(role);
```
> **Note**: `users` contains NO `password_hash` column. Authentication happens in Supabase Auth; FastAPI reads `role`, `hospital_id`, and `is_active` exclusively from `public.users`.

### 4.2 `hospitals`
```sql
CREATE TYPE hospital_type_enum AS ENUM ('GENERAL', 'SPECIALTY', 'TRAUMA', 'CLINIC', 'REGIONAL_HUB');
CREATE TYPE hospital_status_enum AS ENUM ('ACTIVE', 'INACTIVE', 'EMERGENCY');

CREATE TABLE public.hospitals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    code VARCHAR(50) NOT NULL UNIQUE,
    hospital_type hospital_type_enum NOT NULL DEFAULT 'GENERAL',
    bed_capacity INTEGER NOT NULL CHECK (bed_capacity > 0),
    latitude DECIMAL(9, 6) NOT NULL,
    longitude DECIMAL(9, 6) NOT NULL,
    address TEXT,
    region VARCHAR(100) NOT NULL,
    contact_email VARCHAR(255),
    contact_phone VARCHAR(50),
    has_cold_storage BOOLEAN NOT NULL DEFAULT TRUE,
    has_freezer_storage BOOLEAN NOT NULL DEFAULT FALSE,
    status hospital_status_enum NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_hospitals_region ON public.hospitals(region);
CREATE INDEX idx_hospitals_status ON public.hospitals(status);
```

### 4.3 `medicines`
```sql
CREATE TYPE storage_type_enum AS ENUM ('AMBIENT', 'REFRIGERATED', 'FROZEN', 'CONTROLLED');
CREATE TYPE criticality_enum AS ENUM ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW');

CREATE TABLE public.medicines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generic_name VARCHAR(255) NOT NULL,
    brand_name VARCHAR(255),
    atc_code VARCHAR(20),
    category VARCHAR(100) NOT NULL,
    dosage_form VARCHAR(100) NOT NULL,
    strength VARCHAR(100) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    storage_type storage_type_enum NOT NULL DEFAULT 'AMBIENT',
    criticality criticality_enum NOT NULL DEFAULT 'MEDIUM',
    unit_cost DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (unit_cost >= 0),
    min_shelf_life_days INTEGER NOT NULL DEFAULT 60 CHECK (min_shelf_life_days >= 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_medicine_identity UNIQUE (generic_name, dosage_form, strength)
);

CREATE INDEX idx_medicines_category ON public.medicines(category);
CREATE INDEX idx_medicines_criticality ON public.medicines(criticality);
```

### 4.4 `suppliers` & `medicine_compatibility`
```sql
CREATE TABLE public.suppliers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    code VARCHAR(50) NOT NULL UNIQUE,
    contact_email VARCHAR(255),
    contact_phone VARCHAR(50),
    avg_lead_time_days INTEGER NOT NULL DEFAULT 7 CHECK (avg_lead_time_days >= 0),
    reliability_score DECIMAL(4, 3) NOT NULL DEFAULT 0.950 CHECK (reliability_score >= 0 AND reliability_score <= 1),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE public.medicine_compatibility (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    compatible_medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    equivalence_ratio DECIMAL(6, 3) NOT NULL DEFAULT 1.000 CHECK (equivalence_ratio > 0),
    notes TEXT,
    CONSTRAINT chk_no_self_compat CHECK (medicine_id <> compatible_medicine_id),
    CONSTRAINT uq_medicine_compat UNIQUE (medicine_id, compatible_medicine_id)
);
```

### 4.5 `inventory_batches` (Concurrently Locked Stock Table)
```sql
CREATE TYPE batch_status_enum AS ENUM ('ACTIVE', 'QUARANTINE', 'EXPIRED', 'DEPLETED');

CREATE TABLE public.inventory_batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    supplier_id UUID REFERENCES public.suppliers(id) ON DELETE SET NULL,
    batch_number VARCHAR(100) NOT NULL,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    unit_cost DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (unit_cost >= 0),
    manufacture_date DATE,
    expiry_date DATE NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status batch_status_enum NOT NULL DEFAULT 'ACTIVE',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_reserved_lte_on_hand CHECK (quantity_reserved <= quantity_on_hand),
    CONSTRAINT uq_hospital_medicine_batch UNIQUE (hospital_id, medicine_id, batch_number)
);

CREATE INDEX idx_batches_hospital_medicine ON public.inventory_batches(hospital_id, medicine_id);
CREATE INDEX idx_batches_expiry ON public.inventory_batches(expiry_date);
CREATE INDEX idx_batches_hospital_expiry ON public.inventory_batches(hospital_id, expiry_date);
```

### 4.6 `consumption` & `stock_movements`
```sql
CREATE TABLE public.consumption (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    consumption_date DATE NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    department VARCHAR(100),
    notes TEXT,
    recorded_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_consumption_daily_dept UNIQUE (hospital_id, medicine_id, consumption_date, department)
);

CREATE INDEX idx_consumption_lookup ON public.consumption(hospital_id, medicine_id, consumption_date DESC);

CREATE TYPE movement_type_enum AS ENUM (
    'RECEIPT',
    'CONSUMPTION',
    'TRANSFER_OUT',
    'TRANSFER_IN',
    'RESERVATION',
    'RELEASE',
    'ADJUSTMENT',
    'EXPIRED_WRITE_OFF'
);

CREATE TABLE public.stock_movements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    batch_id UUID NOT NULL REFERENCES public.inventory_batches(id) ON DELETE RESTRICT,
    movement_type movement_type_enum NOT NULL,
    quantity_delta INTEGER NOT NULL,
    quantity_after INTEGER NOT NULL CHECK (quantity_after >= 0),
    reference_type VARCHAR(50),
    reference_id UUID,
    reason TEXT,
    performed_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_movements_hospital_created ON public.stock_movements(hospital_id, created_at DESC);
CREATE INDEX idx_movements_batch ON public.stock_movements(batch_id);
```

### 4.7 `reservations`
```sql
CREATE TYPE reservation_status_enum AS ENUM ('ACTIVE', 'FULFILLED', 'RELEASED', 'EXPIRED');

CREATE TABLE public.reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    batch_id UUID NOT NULL REFERENCES public.inventory_batches(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    purpose VARCHAR(255) NOT NULL,
    reference_type VARCHAR(50),
    reference_id UUID,
    status reservation_status_enum NOT NULL DEFAULT 'ACTIVE',
    expires_at TIMESTAMPTZ,
    created_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_reservations_hospital_status ON public.reservations(hospital_id, status);
```

### 4.8 `transfers` & `transfer_items`
```sql
CREATE TYPE transfer_status_enum AS ENUM (
    'DRAFT',
    'PENDING_APPROVAL',
    'APPROVED',
    'REJECTED',
    'DISPATCHED',
    'IN_TRANSIT',
    'RECEIVED',
    'CANCELLED'
);
CREATE TYPE priority_enum AS ENUM ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW');

CREATE TABLE public.transfers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    from_hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE RESTRICT,
    to_hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE RESTRICT,
    status transfer_status_enum NOT NULL DEFAULT 'PENDING_APPROVAL',
    priority priority_enum NOT NULL DEFAULT 'MEDIUM',
    transport_hours DECIMAL(6, 2),
    estimated_cost DECIMAL(12, 2),
    validation_result JSONB,
    notes TEXT,
    rejection_reason TEXT,
    requested_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    dispatched_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    received_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    requested_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    approved_at TIMESTAMPTZ,
    dispatched_at TIMESTAMPTZ,
    received_at TIMESTAMPTZ,
    estimated_arrival TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_different_hospitals CHECK (from_hospital_id <> to_hospital_id)
);

CREATE INDEX idx_transfers_from_hospital ON public.transfers(from_hospital_id, status);
CREATE INDEX idx_transfers_to_hospital ON public.transfers(to_hospital_id, status);

CREATE TABLE public.transfer_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transfer_id UUID NOT NULL REFERENCES public.transfers(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE RESTRICT,
    source_batch_id UUID REFERENCES public.inventory_batches(id) ON DELETE RESTRICT,
    proposed_quantity INTEGER NOT NULL CHECK (proposed_quantity > 0),
    dispatched_quantity INTEGER CHECK (dispatched_quantity >= 0),
    received_quantity INTEGER CHECK (received_quantity >= 0),
    condition VARCHAR(50)
);

CREATE INDEX idx_transfer_items_transfer_id ON public.transfer_items(transfer_id);
```

### 4.9 `procurement`
```sql
CREATE TYPE procurement_status_enum AS ENUM ('PLANNED', 'APPROVED', 'ORDERED', 'IN_TRANSIT', 'RECEIVED', 'CANCELLED');

CREATE TABLE public.procurement (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE RESTRICT,
    supplier_id UUID REFERENCES public.suppliers(id) ON DELETE SET NULL,
    suggested_quantity INTEGER NOT NULL CHECK (suggested_quantity > 0),
    approved_quantity INTEGER CHECK (approved_quantity >= 0),
    unit_cost DECIMAL(12, 2) NOT NULL DEFAULT 0 CHECK (unit_cost >= 0),
    total_cost DECIMAL(14, 2) NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    status procurement_status_enum NOT NULL DEFAULT 'PLANNED',
    priority priority_enum NOT NULL DEFAULT 'MEDIUM',
    expected_delivery_date DATE,
    created_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_procurement_hospital_status ON public.procurement(hospital_id, status);
```

### 4.10 `simulations` & `sim_inventory` (Isolated Copy-on-Write)
```sql
CREATE TYPE simulation_status_enum AS ENUM ('CREATED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED');

CREATE TABLE public.simulations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    scenario_type VARCHAR(50) NOT NULL,
    config JSONB NOT NULL,
    status simulation_status_enum NOT NULL DEFAULT 'CREATED',
    results_summary JSONB,
    created_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE public.sim_inventory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    simulation_id UUID NOT NULL REFERENCES public.simulations(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES public.medicines(id) ON DELETE CASCADE,
    source_batch_id UUID,
    quantity_on_hand INTEGER NOT NULL CHECK (quantity_on_hand >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    expiry_date DATE NOT NULL
);

CREATE INDEX idx_sim_inventory_sim_hosp ON public.sim_inventory(simulation_id, hospital_id, medicine_id);
```

### 4.11 `alerts`, `import_jobs`, and `audit_logs`
```sql
CREATE TYPE alert_severity_enum AS ENUM ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW');

CREATE TABLE public.alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID REFERENCES public.hospitals(id) ON DELETE CASCADE,
    medicine_id UUID REFERENCES public.medicines(id) ON DELETE CASCADE,
    alert_type VARCHAR(50) NOT NULL,
    severity alert_severity_enum NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    read_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_alerts_hospital_unread ON public.alerts(hospital_id, is_read, created_at DESC);

CREATE TABLE public.import_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES public.hospitals(id) ON DELETE CASCADE,
    uploaded_by UUID REFERENCES public.users(id) ON DELETE SET NULL,
    storage_bucket VARCHAR(100) NOT NULL,
    storage_path TEXT NOT NULL,
    import_type VARCHAR(50) NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    total_rows INTEGER NOT NULL DEFAULT 0,
    successful_rows INTEGER NOT NULL DEFAULT 0,
    failed_rows INTEGER NOT NULL DEFAULT 0,
    errors JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id UUID REFERENCES public.users(id) ON DELETE SET NULL,
    actor_role VARCHAR(50) NOT NULL,
    hospital_id UUID REFERENCES public.hospitals(id) ON DELETE SET NULL,
    event_type VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id UUID,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    ip_address VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_hospital_created ON public.audit_logs(hospital_id, created_at DESC);
CREATE INDEX idx_audit_logs_event ON public.audit_logs(event_type, created_at DESC);
```

---

## 5. Transaction & Row-Level Locking Rules

All operations modifying inventory or allocations MUST run inside a single PostgreSQL transaction with row-level locking:

```python
# Conceptual repository pattern (backend/app/repositories/inventory_repo.py)
stmt = (
    select(InventoryBatch)
    .where(
        InventoryBatch.hospital_id == hospital_id,
        InventoryBatch.medicine_id == medicine_id,
        InventoryBatch.status == "ACTIVE",
        InventoryBatch.expiry_date > today,
    )
    .order_by(InventoryBatch.expiry_date.asc(), InventoryBatch.id.asc())
    .with_for_update()  # Acquires PostgreSQL row locks to prevent double allocation
)
```

### Deadlock Prevention
- Always acquire locks in deterministic order: `(hospital_id ASC, medicine_id ASC, expiry_date ASC, batch_id ASC)`.
- Never hold row locks across external HTTP/storage calls or LLM invocations.

---

## 6. Alembic Migration Workflow (Single Source of Truth)

```bash
# Run from backend/ using DIRECT_DATABASE_URL
alembic upgrade head

# Create a new migration after modifying SQLAlchemy models or RLS SQL
alembic revision --autogenerate -m "add_xyz"

# Inspect migration SQL before applying
alembic upgrade head --sql
```

- **Strict Rule**: Do NOT maintain independent SQL schema migrations in `supabase/migrations/`. Alembic owns all schema revisions, RLS policy migrations, and helper functions (`docs/SUPABASE.md` & `docs/RLS_POLICIES.md`).
