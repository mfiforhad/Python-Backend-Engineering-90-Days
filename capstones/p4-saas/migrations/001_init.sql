CREATE ROLE p4_app LOGIN PASSWORD 'p4_app_local_only' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;
GRANT CONNECT ON DATABASE p4 TO p4_app;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE tenants (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 name text NOT NULL,
 slug text NOT NULL UNIQUE,
 plan text NOT NULL DEFAULT 'free' CHECK (plan IN ('free','pro','enterprise')),
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE users (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES tenants(id),
 email text NOT NULL,
 password_hash text NOT NULL,
 role text NOT NULL DEFAULT 'member' CHECK (role IN ('owner','admin','member')),
 is_active boolean NOT NULL DEFAULT true,
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (tenant_id,email)
);
CREATE TABLE projects (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES tenants(id),
 name text NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (tenant_id,name)
);
CREATE TABLE usage_events (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant_id uuid NOT NULL REFERENCES tenants(id),
 event_key text NOT NULL,
 metric text NOT NULL,
 quantity integer NOT NULL CHECK (quantity > 0),
 occurred_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE (tenant_id,event_key)
);
CREATE TABLE audit_log (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant_id uuid NOT NULL REFERENCES tenants(id),
 actor_id uuid REFERENCES users(id),
 action text NOT NULL,
 resource text NOT NULL,
 metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
 created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_usage_tenant_time ON usage_events(tenant_id,occurred_at DESC);

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE users FORCE ROW LEVEL SECURITY;
CREATE POLICY users_tenant_policy ON users
 USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid)
 WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid);
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects FORCE ROW LEVEL SECURITY;
CREATE POLICY projects_tenant_policy ON projects
 USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid)
 WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid);
ALTER TABLE usage_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_events FORCE ROW LEVEL SECURITY;
CREATE POLICY usage_tenant_policy ON usage_events
 USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid)
 WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid);
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_tenant_policy ON audit_log
 USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid)
 WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid);

GRANT USAGE ON SCHEMA public TO p4_app;
GRANT SELECT,INSERT,UPDATE,DELETE ON users,projects,usage_events,audit_log TO p4_app;
GRANT SELECT,INSERT ON tenants TO p4_app;
-- Authentication lookup is narrowly exposed through a SECURITY DEFINER function.
-- The function owner is the migration superuser; the application role gets no table-wide RLS bypass.
CREATE OR REPLACE FUNCTION p4_auth_lookup(p_slug text, p_email text)
RETURNS TABLE(id uuid, tenant_id uuid, password_hash text, role text, is_active boolean)
LANGUAGE sql
SECURITY DEFINER
SET search_path = pg_catalog, public
AS $$
  SELECT u.id,u.tenant_id,u.password_hash,u.role,u.is_active
  FROM public.users AS u
  JOIN public.tenants AS t ON t.id=u.tenant_id
  WHERE t.slug=p_slug AND lower(u.email)=lower(p_email)
  LIMIT 1
$$;
REVOKE ALL ON FUNCTION p4_auth_lookup(text,text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION p4_auth_lookup(text,text) TO p4_app;
GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO p4_app;

CREATE TABLE jobs (
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 tenant_id uuid NOT NULL REFERENCES tenants(id),
 job_key text NOT NULL,
 job_type text NOT NULL,
 payload jsonb NOT NULL,
 status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','done')),
 created_at timestamptz NOT NULL DEFAULT now(),
 completed_at timestamptz,
 UNIQUE(tenant_id,job_key)
);
ALTER TABLE jobs ENABLE ROW LEVEL SECURITY;
ALTER TABLE jobs FORCE ROW LEVEL SECURITY;
CREATE POLICY jobs_tenant_policy ON jobs
 USING (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid)
 WITH CHECK (tenant_id = nullif(current_setting('app.tenant_id',true),'')::uuid);
GRANT SELECT,INSERT,UPDATE,DELETE ON jobs TO p4_app;

CREATE ROLE p4_replicator WITH REPLICATION LOGIN PASSWORD 'p4_replica_local_only';
SELECT pg_create_physical_replication_slot('p4_replica');

CREATE TABLE dr_markers (
    marker text PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
