# MediChain AI — PostgreSQL Row Level Security (RLS) Policies

## 1. Purpose & Security Model

MediChain AI enforces **hospital-level multi-tenant data isolation** directly inside Supabase PostgreSQL using **Row Level Security (RLS)** in addition to FastAPI service-layer RBAC.

### Core Principles

1. **Deny by Default**: Every table in the `public` schema MUST have `ALTER TABLE <table> ENABLE ROW LEVEL SECURITY;` (and `FORCE ROW LEVEL SECURITY` where applicable) enabled via Alembic migrations. Without an explicit matching policy, PostgreSQL returns zero rows and rejects writes.
2. **Zero Trust in Frontend Claims**: RLS policies MUST NOT rely on mutable `auth.jwt() -> 'user_metadata'`. Instead, policies evaluate `auth.uid()` against the authoritative `public.users` table via hardened `SECURITY DEFINER` helper functions.
3. **FastAPI + RLS Alignment**:
   - **Browser/Direct PostgREST / Supabase Realtime**: Runs under PostgreSQL role `authenticated` with Supabase JWT `auth.uid()` populated automatically.
   - **FastAPI User-Scoped Requests**: Executes inside an explicit PostgreSQL transaction that sets transaction-local role and JWT claims (`SET LOCAL ROLE authenticated; SELECT set_config('request.jwt.claims', json_build_object('sub', :user_id::text, 'role', 'authenticated')::text, true);`) so **all application queries execute under RLS enforcement**.
   - **Privileged System / Admin Operations**: Only explicitly scoped background tasks (scheduled jobs, auth user provisioning, health checks) use an isolated service session cleanly separated from request repositories.

---

## 2. Authoritative SQL Helper Functions

Installed and versioned in Alembic alongside table schemas. All helper functions use `SECURITY DEFINER` with `SET search_path = public, auth` to avoid RLS recursion on `public.users`:

```sql
-- Returns the current authenticated active user's role from public.users
CREATE OR REPLACE FUNCTION public.app_user_role()
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, auth
AS $$
  SELECT u.role::text
  FROM public.users u
  WHERE u.id = auth.uid()
    AND u.is_active = TRUE
  LIMIT 1;
$$;

-- Returns the current authenticated active user's assigned hospital_id
CREATE OR REPLACE FUNCTION public.app_user_hospital_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, auth
AS $$
  SELECT u.hospital_id
  FROM public.users u
  WHERE u.id = auth.uid()
    AND u.is_active = TRUE
  LIMIT 1;
$$;

-- True when the user holds network-wide administrative privileges
CREATE OR REPLACE FUNCTION public.is_network_admin()
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, auth
AS $$
  SELECT COALESCE(public.app_user_role() IN ('SUPER_ADMIN', 'NETWORK_ADMIN'), FALSE);
$$;

-- True when user is allowed to write operational data for target_hospital_id
CREATE OR REPLACE FUNCTION public.can_write_hospital(target_hospital_id UUID)
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
SET search_path = public, auth
AS $$
  SELECT
    public.is_network_admin()
    OR (
      public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
      AND public.app_user_hospital_id() = target_hospital_id
    );
$$;
```

> **Security Note**: Revoke `EXECUTE` on internal security helpers from `PUBLIC`/`anon`, and grant `EXECUTE` only to `authenticated` (and `service_role` if needed).

---

## 3. Table-by-Table RLS Access Matrix

| Table | `SUPER_ADMIN` / `NETWORK_ADMIN` | `HOSPITAL_MANAGER` / `PHARMACY_STAFF` | `VIEWER` | `anon` (Unauthenticated) |
|-------|--------------------------------|---------------------------------------|----------|--------------------------|
| `users` | Full CRUD (`SUPER_ADMIN` required to manage admin roles) | `SELECT` own row + hospital teammates | `SELECT` own row only | **No access** |
| `hospitals` | Full CRUD | `SELECT` active network hospitals (needed for transfer partner selection); `UPDATE` denied (or restricted to `NETWORK_ADMIN`) | `SELECT` active network hospitals (or assigned hospital — see Decision Log) | **No access** |
| `medicines`, `suppliers`, `medicine_compatibility` | Full CRUD | `SELECT` only | `SELECT` only | **No access** |
| `inventory_batches` | Full CRUD across all hospitals | `SELECT`, `INSERT`, `UPDATE` own `hospital_id` only (`DELETE` admin-only) | `SELECT` scoped (`hospital_id = app_user_hospital_id()` or network if unassigned) | **No access** |
| `consumption` | Full CRUD | `SELECT`, `INSERT` own `hospital_id` only (`UPDATE` by `HOSPITAL_MANAGER`+) | `SELECT` scoped | **No access** |
| `stock_movements` | `SELECT`, `INSERT` (append-only audit ledger) | `SELECT`, `INSERT` own `hospital_id` only (no `UPDATE`/`DELETE`) | `SELECT` scoped | **No access** |
| `reservations` | Full CRUD | `SELECT`, `INSERT`, `UPDATE` own `hospital_id` only | `SELECT` scoped | **No access** |
| `transfers` | Full CRUD (`approve`/`reject` requires `NETWORK_ADMIN`+) | `SELECT` where `from_hospital_id` OR `to_hospital_id` matches `app_user_hospital_id()`; `INSERT` where `from_hospital_id` matches (or recipient request if policy allows); `UPDATE` only valid state transitions for involved hospital | `SELECT` where `from_hospital_id` OR `to_hospital_id` matches `app_user_hospital_id()` (or network if unassigned) | **No access** |
| `transfer_items` | Full CRUD | Scoped via parent `transfers` (`EXISTS` join to `transfers` visibility) | Scoped `SELECT` via parent `transfers` | **No access** |
| `procurement` | Full CRUD | `SELECT`, `INSERT`, `UPDATE` own `hospital_id` (`HOSPITAL_MANAGER` for approval-level actions) | `SELECT` scoped | **No access** |
| `simulations` | Full CRUD | `SELECT`, `INSERT`, `UPDATE`, `DELETE` simulations `created_by = auth.uid()` or matching `hospital_id` | `SELECT` if permitted (no mutations) | **No access** |
| `sim_inventory` | Full CRUD | Scoped via parent `simulations` (`created_by = auth.uid()` or `hospital_id`) | `SELECT` via parent `simulations` | **No access** |
| `alerts` | Full CRUD | `SELECT`, `UPDATE` (`is_read`, `read_at`) own `hospital_id` | `SELECT` scoped | **No access** |
| `audit_logs` | `SELECT` only (`INSERT` by server/triggers; immutable: no `UPDATE`/`DELETE`) | `SELECT` own `hospital_id` / own actions only | **No access** | **No access** |
| `import_jobs` | Full CRUD | `SELECT`, `INSERT` own `hospital_id` | **No access** | **No access** |

---

## 4. Reference SQL Policies (Enforced in Alembic Migrations)

### 4.1 `users` Table
```sql
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;

CREATE POLICY users_select_policy ON public.users
FOR SELECT TO authenticated
USING (
  public.is_network_admin()
  OR id = auth.uid()
  OR (
    public.app_user_role() = 'HOSPITAL_MANAGER'
    AND hospital_id = public.app_user_hospital_id()
  )
);

-- Role/hospital changes are restricted to SUPER_ADMIN / NETWORK_ADMIN via backend Admin API
CREATE POLICY users_admin_write_policy ON public.users
FOR ALL TO authenticated
USING (public.app_user_role() = 'SUPER_ADMIN')
WITH CHECK (public.app_user_role() = 'SUPER_ADMIN');
```

### 4.2 Hospital-Scoped Operational Tables (e.g., `inventory_batches`, `consumption`, `reservations`, `procurement`, `alerts`, `import_jobs`)
```sql
ALTER TABLE public.inventory_batches ENABLE ROW LEVEL SECURITY;

CREATE POLICY inventory_batches_select ON public.inventory_batches
FOR SELECT TO authenticated
USING (
  public.is_network_admin()
  OR hospital_id = public.app_user_hospital_id()
  OR (public.app_user_role() = 'VIEWER' AND public.app_user_hospital_id() IS NULL)
);

CREATE POLICY inventory_batches_insert ON public.inventory_batches
FOR INSERT TO authenticated
WITH CHECK (public.can_write_hospital(hospital_id));

CREATE POLICY inventory_batches_update ON public.inventory_batches
FOR UPDATE TO authenticated
USING (public.can_write_hospital(hospital_id))
WITH CHECK (public.can_write_hospital(hospital_id));

CREATE POLICY inventory_batches_delete ON public.inventory_batches
FOR DELETE TO authenticated
USING (public.is_network_admin());
```

> **Note on Immutable Ledger (`stock_movements` & `audit_logs`)**:
> No `UPDATE` or `DELETE` policies are created on `stock_movements` or `audit_logs` for any `authenticated` user so financial/clinical stock history remains tamper-evident.

### 4.3 Inter-Hospital Transfers (`transfers` & `transfer_items`)
```sql
ALTER TABLE public.transfers ENABLE ROW LEVEL SECURITY;

CREATE POLICY transfers_select ON public.transfers
FOR SELECT TO authenticated
USING (
  public.is_network_admin()
  OR from_hospital_id = public.app_user_hospital_id()
  OR to_hospital_id = public.app_user_hospital_id()
  OR (public.app_user_role() = 'VIEWER' AND public.app_user_hospital_id() IS NULL)
);

CREATE POLICY transfers_insert ON public.transfers
FOR INSERT TO authenticated
WITH CHECK (
  public.is_network_admin()
  OR (
    public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
    AND (
      from_hospital_id = public.app_user_hospital_id()
      OR to_hospital_id = public.app_user_hospital_id()
    )
  )
);

CREATE POLICY transfers_update ON public.transfers
FOR UPDATE TO authenticated
USING (
  public.is_network_admin()
  OR (
    public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
    AND (
      from_hospital_id = public.app_user_hospital_id()
      OR to_hospital_id = public.app_user_hospital_id()
    )
  )
)
WITH CHECK (
  public.is_network_admin()
  OR (
    public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
    AND (
      from_hospital_id = public.app_user_hospital_id()
      OR to_hospital_id = public.app_user_hospital_id()
    )
  )
);
```

And for `transfer_items`:
```sql
ALTER TABLE public.transfer_items ENABLE ROW LEVEL SECURITY;

CREATE POLICY transfer_items_select ON public.transfer_items
FOR SELECT TO authenticated
USING (
  EXISTS (
    SELECT 1 FROM public.transfers t
    WHERE t.id = transfer_items.transfer_id
      AND (
        public.is_network_admin()
        OR t.from_hospital_id = public.app_user_hospital_id()
        OR t.to_hospital_id = public.app_user_hospital_id()
        OR (public.app_user_role() = 'VIEWER' AND public.app_user_hospital_id() IS NULL)
      )
  )
);
```

> **Column-Level Workflow Separation**: Transition rules (e.g., only `NETWORK_ADMIN`/`SUPER_ADMIN` can transition `PENDING_APPROVAL -> APPROVED/REJECTED`; only donor hospital staff can `DISPATCH`; only recipient hospital staff can `RECEIVE`) are enforced by FastAPI service guards inside locked transactions, backed by optional PostgreSQL trigger validation if direct client access is ever opened.

### 4.4 Shared Reference Catalogs (`medicines`, `suppliers`, `medicine_compatibility`, `hospitals`)
```sql
ALTER TABLE public.medicines ENABLE ROW LEVEL SECURITY;

CREATE POLICY medicines_select ON public.medicines
FOR SELECT TO authenticated
USING (TRUE);

CREATE POLICY medicines_admin_write ON public.medicines
FOR ALL TO authenticated
USING (public.is_network_admin())
WITH CHECK (public.is_network_admin());
```

### 4.5 Simulation Isolation (`simulations` & `sim_inventory`)
```sql
ALTER TABLE public.simulations ENABLE ROW LEVEL SECURITY;

CREATE POLICY simulations_select ON public.simulations
FOR SELECT TO authenticated
USING (
  public.is_network_admin()
  OR created_by = auth.uid()
);

CREATE POLICY simulations_write ON public.simulations
FOR ALL TO authenticated
USING (
  public.is_network_admin()
  OR (
    public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
    AND created_by = auth.uid()
  )
)
WITH CHECK (
  public.is_network_admin()
  OR (
    public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
    AND created_by = auth.uid()
  )
);
```

---

## 5. Supabase Storage Bucket RLS (`storage.objects`)

Objects in private buckets (`csv-imports`, `report-exports`) follow path `{hospital_id}/{owner_or_job_id}/{filename}`:

```sql
-- Example policy on storage.objects (applied only to Supabase Storage schema)
CREATE POLICY hospital_bucket_select ON storage.objects
FOR SELECT TO authenticated
USING (
  bucket_id IN ('csv-imports', 'report-exports')
  AND (
    public.is_network_admin()
    OR (storage.foldername(name))[1] = public.app_user_hospital_id()::text
  )
);

CREATE POLICY hospital_bucket_insert ON storage.objects
FOR INSERT TO authenticated
WITH CHECK (
  bucket_id IN ('csv-imports', 'report-exports')
  AND (
    public.is_network_admin()
    OR (
      public.app_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
      AND (storage.foldername(name))[1] = public.app_user_hospital_id()::text
    )
  )
);
```

---

## 6. Performance & Indexing Guidelines for RLS

1. Every hospital-scoped table MUST have an index on `hospital_id` (and `transfers` on both `from_hospital_id` and `to_hospital_id`).
2. Helper functions (`app_user_role()`, `app_user_hospital_id()`, `is_network_admin()`) are declared `STABLE` so PostgreSQL caches their evaluation per SQL statement rather than re-running subqueries per row.
3. All RLS policies MUST be verified with automated integration tests (testing cross-hospital `SELECT`, `INSERT`, `UPDATE`, `DELETE`, `VIEWER` write denial, and `anon` zero-row denial).
