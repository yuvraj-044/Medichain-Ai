-- MediChain AI — Supabase PostgreSQL Schema Synchronization & Row Level Security (RLS)
-- Apply via Supabase SQL Editor or `supabase db push` once linked to a Supabase project.

-- 1. Ensure StockMovement audit columns exist
ALTER TABLE IF EXISTS stock_movements
    ADD COLUMN IF NOT EXISTS quantity_before INTEGER,
    ADD COLUMN IF NOT EXISTS quantity_after INTEGER,
    ADD COLUMN IF NOT EXISTS reason VARCHAR(500);

-- 2. Extend user_role enum safely if PROCUREMENT_OFFICER is missing
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'userrole') THEN
        ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'PROCUREMENT_OFFICER';
    END IF;
END $$;

-- 3. Helper functions for JWT / user-table hospital scoping under Supabase Auth
CREATE OR REPLACE FUNCTION public.medichain_user_role()
RETURNS TEXT
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
    SELECT COALESCE(
        (SELECT role::text FROM public.users WHERE id = auth.uid() OR email = auth.jwt()->>'email' LIMIT 1),
        'VIEWER'
    );
$$;

CREATE OR REPLACE FUNCTION public.medichain_user_hospital_id()
RETURNS UUID
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
    SELECT hospital_id FROM public.users
    WHERE id = auth.uid() OR email = auth.jwt()->>'email'
    LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION public.medichain_is_network_admin()
RETURNS BOOLEAN
LANGUAGE sql
STABLE
SECURITY DEFINER
AS $$
    SELECT public.medichain_user_role() IN ('SUPER_ADMIN', 'NETWORK_ADMIN');
$$;

-- 4. Enable Row Level Security on hospital-scoped tables
ALTER TABLE IF EXISTS hospitals ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS inventory_batches ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS consumption ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS stock_movements ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS reservations ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS transfers ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS procurement ENABLE ROW LEVEL SECURITY;
ALTER TABLE IF EXISTS alerts ENABLE ROW LEVEL SECURITY;

-- 5. Hospital isolation policies
DROP POLICY IF EXISTS hospitals_read_policy ON hospitals;
CREATE POLICY hospitals_read_policy ON hospitals
    FOR SELECT USING (
        public.medichain_is_network_admin()
        OR id = public.medichain_user_hospital_id()
    );

DROP POLICY IF EXISTS inventory_isolation_policy ON inventory_batches;
CREATE POLICY inventory_isolation_policy ON inventory_batches
    FOR ALL USING (
        public.medichain_is_network_admin()
        OR hospital_id = public.medichain_user_hospital_id()
    )
    WITH CHECK (
        public.medichain_is_network_admin()
        OR (
            hospital_id = public.medichain_user_hospital_id()
            AND public.medichain_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
        )
    );

DROP POLICY IF EXISTS consumption_isolation_policy ON consumption;
CREATE POLICY consumption_isolation_policy ON consumption
    FOR ALL USING (
        public.medichain_is_network_admin()
        OR hospital_id = public.medichain_user_hospital_id()
    )
    WITH CHECK (
        public.medichain_is_network_admin()
        OR (
            hospital_id = public.medichain_user_hospital_id()
            AND public.medichain_user_role() IN ('HOSPITAL_MANAGER', 'PHARMACY_STAFF')
        )
    );

DROP POLICY IF EXISTS movements_isolation_policy ON stock_movements;
CREATE POLICY movements_isolation_policy ON stock_movements
    FOR SELECT USING (
        public.medichain_is_network_admin()
        OR hospital_id = public.medichain_user_hospital_id()
    );

DROP POLICY IF EXISTS transfers_isolation_policy ON transfers;
CREATE POLICY transfers_isolation_policy ON transfers
    FOR ALL USING (
        public.medichain_is_network_admin()
        OR from_hospital_id = public.medichain_user_hospital_id()
        OR to_hospital_id = public.medichain_user_hospital_id()
    );

DROP POLICY IF EXISTS procurement_isolation_policy ON procurement;
CREATE POLICY procurement_isolation_policy ON procurement
    FOR ALL USING (
        public.medichain_is_network_admin()
        OR hospital_id = public.medichain_user_hospital_id()
        OR public.medichain_user_role() = 'PROCUREMENT_OFFICER'
    );

DROP POLICY IF EXISTS alerts_isolation_policy ON alerts;
CREATE POLICY alerts_isolation_policy ON alerts
    FOR ALL USING (
        public.medichain_is_network_admin()
        OR hospital_id = public.medichain_user_hospital_id()
    );
