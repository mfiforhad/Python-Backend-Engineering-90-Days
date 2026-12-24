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

CREATE TABLE click_events (
 event_id uuid PRIMARY KEY,
 code varchar(16) NOT NULL REFERENCES links(code),
 occurred_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE link_stats (
 code varchar(16) PRIMARY KEY REFERENCES links(code),
 clicks bigint NOT NULL DEFAULT 0 CHECK (clicks >= 0),
 updated_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT,INSERT,UPDATE,DELETE ON click_events,link_stats TO p6_app;
