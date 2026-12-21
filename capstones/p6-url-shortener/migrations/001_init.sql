CREATE ROLE p6_app LOGIN PASSWORD 'p6_app_local_only' NOSUPERUSER NOCREATEDB NOCREATEROLE;
GRANT CONNECT ON DATABASE p6 TO p6_app;
CREATE TABLE links (
  code varchar(16) PRIMARY KEY,
  target_url text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  expires_at timestamptz,
  active boolean NOT NULL DEFAULT true
);
CREATE INDEX ix_links_expiry ON links(expires_at) WHERE expires_at IS NOT NULL;
GRANT USAGE ON SCHEMA public TO p6_app;
GRANT SELECT,INSERT,UPDATE ON links TO p6_app;
