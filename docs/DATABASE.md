# MediChain AI - Database Schema

## Overview
PostgreSQL database with SQLAlchemy 2.0 async ORM. All tables use UUID primary keys. Soft deletes via `deleted_at` timestamp. Audit timestamps on all tables (`created_at`, `updated_at`).

## Entity Relationship Diagram

```
┌─────────────┐       ┌──────────────────┐       ┌─────────────┐
│   users     │       │    hospitals     │       │  medicines  │
├─────────────┤       ├──────────────────┤       ├─────────────┤
│ id (PK)     │       │ id (PK)          │       │ id (PK)     │
│ email       │       │ name             │       │ generic_name│
│ password_hash│      │ hospital_type    │       │ brand_name  │
│ full_name   │       │ address          │       │ strength    │
│ role        │       │ latitude         │       │ form        │
│ hospital_id │───────│ longitude        │       │ route       │
│ is_active   │       │ contact_phone    │       │ atc_code    │
│ created_at  │       │ contact_email    │       │ category    │
│ updated_at  │       │ bed_capacity     │       │ storage_temp_min│
│ deleted_at  │       │ departments      │       │ storage_temp_max│
└─────────────┘       │ is_active        │       │ humidity_range│
        │             │ created_at       │       │ light_sensitive│
        │             │ updated_at       │       │ cold_chain    │
        │             │ deleted_at       │       │ controlled_schedule│
        │             └────────┬─────────┘       │ is_active     │
        │                      │                 │ created_at    │
        │                      │                 │ updated_at    │
        │                      │                 │ deleted_at    │
        │                      │                 └──────┬────────┘
        │                      │                        │
        │         ┌────────────┼────────────┐           │
        │         │            │            │           │
        ▼         ▼            ▼            ▼           ▼
┌─────────────────────────────────────────────────────────────────┐
│                      inventory_batches                          │
├─────────────────────────────────────────────────────────────────┤
│ id (PK)          │ hospital_id (FK) │ medicine_id (FK)        │
│ batch_number     │ expiry_date      │ manufacture_date        │
│ quantity_on_hand │ quantity_reserved│ unit_cost               │
│ storage_location │ supplier_id      │ received_date           │
│ is_active        │ created_at       │ updated_at              │
│ deleted_at       └──────────────────┴─────────────────────────┘
                              │
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌─────────────────┐
│  consumption  │   │  stock_movements│   │   reservations  │
├───────────────┤   ├─────────────────┤   ├─────────────────┤
│ id (PK)       │   │ id (PK)         │   │ id (PK)         │
│ hospital_id   │   │ hospital_id     │   │ hospital_id     │
│ medicine_id   │   │ medicine_id     │   │ medicine_id     │
│ batch_id (FK) │   │ batch_id (FK)   │   │ batch_id (FK)   │
│ quantity      │   │ quantity        │   │ quantity        │
│ consumption_dt│   │ movement_type   │   │ reason          │
│ department    │   │ reference_type  │   │ expires_at      │
│ created_at    │   │ reference_id    │   │ created_at      │
└───────────────┘   │ performed_by    │   │ released_at     │
                    │ notes           │   └─────────────────┘
                    │ created_at      │
                    └─────────────────┘
                              │
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌─────────────────┐
│   transfers   │   │ transfer_items  │   │  procurement    │
├───────────────┤   ├─────────────────┤   ├─────────────────┤
│ id (PK)       │   │ id (PK)         │   │ id (PK)         │
│ proposal_id   │   │ transfer_id     │   │ hospital_id     │
│ from_hospital │   │ medicine_id     │   │ medicine_id     │
│ to_hospital   │   │ batch_id        │   │ suggested_qty   │
│ status        │   │ proposed_qty    │   │ approved_qty    │
│ priority      │   │ dispatched_qty  │   │ supplier_id     │
│ requested_by  │   │ received_qty    │   │ expected_date   │
│ approved_by   │   │ notes           │   │ status          │
│ dispatched_by │   └─────────────────┘   │ notes           │
│ received_by   │                         │ created_at      │
│ requested_at  │                         │ updated_at      │
│ approved_at   │                         └─────────────────┘
│ dispatched_at │
│ received_at   │
│ transport_time│
│ notes         │
│ created_at    │
│ updated_at    │
└───────────────┘
                              │
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌───────────────┐   ┌─────────────────┐   ┌─────────────────┐
│ simulations   │   │ sim_inventory   │   │  alerts         │
├───────────────┤   ├─────────────────┤   ├─────────────────┤
│ id (PK)       │   │ id (PK)         │   │ id (PK)         │
│ name          │   │ simulation_id   │   │ hospital_id     │
│ description   │   │ hospital_id     │   │ medicine_id     │
│ config        │   │ medicine_id     │   │ batch_id        │
│ status        │   │ batch_id        │   │ alert_type      │
│ created_by    │   │ quantity_on_hand│   │ severity        │
│ started_at    │   │ quantity_reserved│  │ message         │
│ completed_at  │   └─────────────────┘   │ is_read         │
│ created_at    │                         │ created_at      │
└───────────────┘                         └─────────────────┘
```

## Table Definitions

### users
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL CHECK (role IN ('SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER')),
    hospital_id UUID REFERENCES hospitals(id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT TRUE,
    last_login_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_hospital_id ON users(hospital_id);
CREATE INDEX idx_users_role ON users(role);
CREATE INDEX idx_users_deleted_at ON users(deleted_at) WHERE deleted_at IS NULL;
```

### hospitals
```sql
CREATE TABLE hospitals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    hospital_type VARCHAR(50) NOT NULL CHECK (hospital_type IN ('GENERAL', 'SPECIALTY', 'CLINIC', 'EMERGENCY')),
    address TEXT,
    latitude DECIMAL(10, 8),
    longitude DECIMAL(11, 8),
    contact_phone VARCHAR(50),
    contact_email VARCHAR(255),
    bed_capacity INTEGER,
    departments JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_hospitals_type ON hospitals(hospital_type);
CREATE INDEX idx_hospitals_location ON hospitals(latitude, longitude);
CREATE INDEX idx_hospitals_deleted_at ON hospitals(deleted_at) WHERE deleted_at IS NULL;
```

### medicines
```sql
CREATE TABLE medicines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    generic_name VARCHAR(255) NOT NULL,
    brand_name VARCHAR(255),
    strength VARCHAR(100) NOT NULL,
    form VARCHAR(50) NOT NULL CHECK (form IN ('TABLET', 'CAPSULE', 'SYRUP', 'INJECTION', 'CREAM', 'DROPS', 'INHALER', 'PATCH', 'SUPPOSITORY', 'OTHER')),
    route VARCHAR(50) NOT NULL CHECK (route IN ('ORAL', 'IV', 'IM', 'SC', 'TOPICAL', 'INHALATION', 'RECTAL', 'SUBLINGUAL', 'TRANSDERMAL', 'OTHER')),
    atc_code VARCHAR(10),
    category VARCHAR(100),
    storage_temp_min DECIMAL(4, 1),
    storage_temp_max DECIMAL(4, 1),
    humidity_range VARCHAR(50),
    light_sensitive BOOLEAN DEFAULT FALSE,
    cold_chain BOOLEAN DEFAULT FALSE,
    controlled_schedule VARCHAR(20) CHECK (controlled_schedule IN ('NONE', 'SCHEDULE_1', 'SCHEDULE_2', 'SCHEDULE_3', 'SCHEDULE_4', 'SCHEDULE_5')),
    substitution_group_id UUID REFERENCES medicines(id) ON DELETE SET NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE UNIQUE INDEX idx_medicines_unique ON medicines(generic_name, strength, form, route) WHERE deleted_at IS NULL;
CREATE INDEX idx_medicines_category ON medicines(category);
CREATE INDEX idx_medicines_atc_code ON medicines(atc_code);
CREATE INDEX idx_medicines_substitution ON medicines(substitution_group_id);
CREATE INDEX idx_medicines_deleted_at ON medicines(deleted_at) WHERE deleted_at IS NULL;
```

### inventory_batches
```sql
CREATE TABLE inventory_batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_number VARCHAR(100) NOT NULL,
    expiry_date DATE NOT NULL,
    manufacture_date DATE,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    unit_cost DECIMAL(12, 4),
    storage_location VARCHAR(100),
    supplier_id UUID,
    received_date DATE DEFAULT CURRENT_DATE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT chk_reserved_not_exceed_on_hand CHECK (quantity_reserved <= quantity_on_hand),
    CONSTRAINT uq_batch_per_hospital_medicine UNIQUE (hospital_id, medicine_id, batch_number)
);

CREATE INDEX idx_inventory_hospital ON inventory_batches(hospital_id);
CREATE INDEX idx_inventory_medicine ON inventory_batches(medicine_id);
CREATE INDEX idx_inventory_expiry ON inventory_batches(expiry_date);
CREATE INDEX idx_inventory_batch_number ON inventory_batches(batch_number);
CREATE INDEX idx_inventory_active ON inventory_batches(hospital_id, medicine_id) WHERE is_active AND deleted_at IS NULL;
```

### consumption
```sql
CREATE TABLE consumption (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    consumption_date DATE NOT NULL DEFAULT CURRENT_DATE,
    department VARCHAR(100),
    patient_days INTEGER,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_consumption_hospital_date ON consumption(hospital_id, consumption_date DESC);
CREATE INDEX idx_consumption_medicine_date ON consumption(medicine_id, consumption_date DESC);
CREATE INDEX idx_consumption_batch ON consumption(batch_id);
CREATE INDEX idx_consumption_department ON consumption(department);
```

### stock_movements
```sql
CREATE TABLE stock_movements (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL,
    movement_type VARCHAR(30) NOT NULL CHECK (movement_type IN ('RECEIPT', 'ISSUE', 'TRANSFER_OUT', 'TRANSFER_IN', 'ADJUSTMENT_IN', 'ADJUSTMENT_OUT', 'DISPOSAL', 'RETURN', 'RESERVATION', 'RESERVATION_RELEASE')),
    reference_type VARCHAR(30) CHECK (reference_type IN ('TRANSFER', 'PROCUREMENT', 'CONSUMPTION', 'MANUAL', 'SIMULATION')),
    reference_id UUID,
    performed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_movements_hospital_date ON stock_movements(hospital_id, created_at DESC);
CREATE INDEX idx_movements_medicine_date ON stock_movements(medicine_id, created_at DESC);
CREATE INDEX idx_movements_batch ON stock_movements(batch_id);
CREATE INDEX idx_movements_reference ON stock_movements(reference_type, reference_id);
CREATE INDEX idx_movements_type ON stock_movements(movement_type);
```

### reservations
```sql
CREATE TABLE reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    reason VARCHAR(255) NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    released_at TIMESTAMP WITH TIME ZONE,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL
);

CREATE INDEX idx_reservations_hospital_medicine ON reservations(hospital_id, medicine_id);
CREATE INDEX idx_reservations_batch ON reservations(batch_id);
CREATE INDEX idx_reservations_expires ON reservations(expires_at) WHERE released_at IS NULL;
```

### transfers
```sql
CREATE TABLE transfers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    proposal_id UUID,
    from_hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    to_hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    status VARCHAR(30) NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'PENDING_APPROVAL', 'APPROVED', 'DISPATCHED', 'IN_TRANSIT', 'DELIVERED', 'RECEIVED', 'PARTIALLY_RECEIVED', 'REJECTED', 'CANCELLED', 'EXPIRED')),
    priority VARCHAR(20) DEFAULT 'NORMAL' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'CRITICAL', 'EMERGENCY')),
    requested_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    dispatched_by UUID REFERENCES users(id) ON DELETE SET NULL,
    received_by UUID REFERENCES users(id) ON DELETE SET NULL,
    requested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    approved_at TIMESTAMP WITH TIME ZONE,
    dispatched_at TIMESTAMP WITH TIME ZONE,
    received_at TIMESTAMP WITH TIME ZONE,
    transport_time_hours DECIMAL(6, 2),
    estimated_arrival TIMESTAMP WITH TIME ZONE,
    actual_arrival TIMESTAMP WITH TIME ZONE,
    notes TEXT,
    rejection_reason TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT chk_different_hospitals CHECK (from_hospital_id != to_hospital_id)
);

CREATE INDEX idx_transfers_from_hospital ON transfers(from_hospital_id);
CREATE INDEX idx_transfers_to_hospital ON transfers(to_hospital_id);
CREATE INDEX idx_transfers_status ON transfers(status);
CREATE INDEX idx_transfers_proposal ON transfers(proposal_id);
CREATE INDEX idx_transfers_dates ON transfers(requested_at DESC);
```

### transfer_items
```sql
CREATE TABLE transfer_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transfer_id UUID NOT NULL REFERENCES transfers(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    proposed_quantity INTEGER NOT NULL CHECK (proposed_quantity > 0),
    dispatched_quantity INTEGER DEFAULT 0 CHECK (dispatched_quantity >= 0),
    received_quantity INTEGER DEFAULT 0 CHECK (received_quantity >= 0),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT chk_dispatched_not_exceed_proposed CHECK (dispatched_quantity <= proposed_quantity),
    CONSTRAINT chk_received_not_exceed_dispatched CHECK (received_quantity <= dispatched_quantity)
);

CREATE INDEX idx_transfer_items_transfer ON transfer_items(transfer_id);
CREATE INDEX idx_transfer_items_medicine ON transfer_items(medicine_id);
CREATE INDEX idx_transfer_items_batch ON transfer_items(batch_id);
```

### procurement
```sql
CREATE TABLE procurement (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    suggested_quantity INTEGER NOT NULL CHECK (suggested_quantity > 0),
    approved_quantity INTEGER CHECK (approved_quantity > 0),
    supplier_id UUID,
    unit_cost DECIMAL(12, 4),
    total_cost DECIMAL(14, 4),
    expected_delivery_date DATE,
    actual_delivery_date DATE,
    status VARCHAR(30) DEFAULT 'PLANNED' CHECK (status IN ('PLANNED', 'APPROVED', 'ORDERED', 'PARTIALLY_RECEIVED', 'RECEIVED', 'CANCELLED')),
    priority VARCHAR(20) DEFAULT 'NORMAL' CHECK (priority IN ('LOW', 'NORMAL', 'HIGH', 'CRITICAL')),
    notes TEXT,
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    approved_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_procurement_hospital ON procurement(hospital_id);
CREATE INDEX idx_procurement_medicine ON procurement(medicine_id);
CREATE INDEX idx_procurement_status ON procurement(status);
CREATE INDEX idx_procurement_dates ON procurement(expected_delivery_date);
```

### simulations
```sql
CREATE TABLE simulations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    config JSONB NOT NULL,
    status VARCHAR(30) DEFAULT 'CREATED' CHECK (status IN ('CREATED', 'RUNNING', 'COMPLETED', 'FAILED', 'CANCELLED')),
    created_by UUID REFERENCES users(id) ON DELETE SET NULL,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    duration_seconds INTEGER,
    results_summary JSONB,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_simulations_status ON simulations(status);
CREATE INDEX idx_simulations_created_by ON simulations(created_by);
```

### sim_inventory (simulation-specific inventory state)
```sql
CREATE TABLE sim_inventory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    simulation_id UUID NOT NULL REFERENCES simulations(id) ON DELETE CASCADE,
    hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    quantity_on_hand INTEGER NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved INTEGER NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT uq_sim_inventory UNIQUE (simulation_id, hospital_id, medicine_id, batch_id)
);

CREATE INDEX idx_sim_inventory_simulation ON sim_inventory(simulation_id);
CREATE INDEX idx_sim_inventory_hospital ON sim_inventory(hospital_id);
```

### alerts
```sql
CREATE TABLE alerts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    hospital_id UUID REFERENCES hospitals(id) ON DELETE CASCADE,
    medicine_id UUID REFERENCES medicines(id) ON DELETE CASCADE,
    batch_id UUID REFERENCES inventory_batches(id) ON DELETE SET NULL,
    alert_type VARCHAR(50) NOT NULL CHECK (alert_type IN ('STOCKOUT_RISK', 'LOW_STOCK', 'EXPIRY_SOON', 'EXPIRED', 'SURPLUS_DETECTED', 'TRANSFER_PROPOSED', 'TRANSFER_APPROVED', 'TRANSFER_DISPATCHED', 'TRANSFER_RECEIVED', 'PROCUREMENT_NEEDED', 'SIMULATION_COMPLETE')),
    severity VARCHAR(20) NOT NULL DEFAULT 'INFO' CHECK (severity IN ('INFO', 'WARNING', 'HIGH', 'CRITICAL')),
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    metadata JSONB DEFAULT '{}',
    is_read BOOLEAN DEFAULT FALSE,
    read_by UUID REFERENCES users(id) ON DELETE SET NULL,
    read_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_alerts_hospital ON alerts(hospital_id);
CREATE INDEX idx_alerts_unread ON alerts(hospital_id, is_read) WHERE is_read = FALSE;
CREATE INDEX idx_alerts_type ON alerts(alert_type);
CREATE INDEX idx_alerts_created ON alerts(created_at DESC);
```

### suppliers (optional, for procurement)
```sql
CREATE TABLE suppliers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    contact_email VARCHAR(255),
    contact_phone VARCHAR(50),
    address TEXT,
    lead_time_days INTEGER DEFAULT 7,
    minimum_order_value DECIMAL(12, 2),
    payment_terms VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_preferred BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);
```

### medicine_compatibility (for transfer validation)
```sql
CREATE TABLE medicine_compatibility (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    medicine_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    compatible_with_id UUID NOT NULL REFERENCES medicines(id) ON DELETE CASCADE,
    compatibility_type VARCHAR(30) CHECK (compatibility_type IN ('SUBSTITUTE', 'COMPATIBLE_IV', 'INCOMPATIBLE_IV', 'SAME_THERAPEUTIC_CLASS')),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    CONSTRAINT uq_compatibility UNIQUE (medicine_id, compatible_with_id, compatibility_type)
);

CREATE INDEX idx_compatibility_medicine ON medicine_compatibility(medicine_id);
```

## Key Constraints & Business Rules Enforced at DB Level

1. **Inventory Integrity**: `quantity_reserved <= quantity_on_hand`
2. **Transfer Validation**: `dispatched_quantity <= proposed_quantity`, `received_quantity <= dispatched_quantity`
3. **Unique Batches**: One batch number per hospital-medicine combination
4. **Transfer Hospitals**: `from_hospital_id != to_hospital_id`
5. **Soft Deletes**: All tables have `deleted_at`, queries filter `WHERE deleted_at IS NULL`
6. **Audit Trail**: `stock_movements` records every inventory change

## Indexes for Performance

- Composite indexes for common query patterns
- Partial indexes for active records only
- Date-based indexes for time-series queries
- Foreign key indexes for JOIN performance

## Migration Strategy

1. Initial migration creates all tables
2. Seed data migration for reference data (medicines, hospital types)
3. Subsequent migrations for schema changes only
4. Alembic revision files in `alembic/versions/`
5. Run migrations on startup: `alembic upgrade head`