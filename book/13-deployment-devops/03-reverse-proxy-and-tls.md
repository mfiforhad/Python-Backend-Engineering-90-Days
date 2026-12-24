# 13.3 — Reverse Proxy and TLS

Put Nginx in front of the API, configure HTTPS and WebSockets, and validate the edge configuration.

## Part C — 🟢 Nginx, HTTPS, and the hard edges

### C.1 Why a reverse proxy

Nginx (or Caddy, Traefik, or a cloud load balancer) gives you TLS in one place, request limits, timeouts, compression, and a stable public entry point while the app stays private. It also terminates WebSocket upgrades cleanly if configured correctly.

### C.2 The configuration

```nginx
# FILE: deploy/nginx.conf
worker_processes auto;

events { worker_connections 1024; }

http {
  include /etc/nginx/mime.types;
  default_type application/octet-stream;
  sendfile on;
  server_tokens off;

  map $http_upgrade $connection_upgrade {
    default upgrade;
    ''      close;
  }

  upstream api {
    server api:8000;
    keepalive 32;
  }

  server {
    listen 80;
    server_name _;
    return 301 https://$host$request_uri;
  }

  server {
    listen 443 ssl;
    http2 on;
    server_name _;

    ssl_certificate     /etc/nginx/certs/fullchain.pem;
    ssl_certificate_key /etc/nginx/certs/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;

    client_max_body_size 10m;
    proxy_read_timeout 60s;
    proxy_send_timeout 60s;

    location / {
      proxy_pass http://api;
      proxy_http_version 1.1;
      proxy_set_header Host $host;
      proxy_set_header X-Real-IP $remote_addr;
      proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
      proxy_set_header X-Forwarded-Proto $scheme;
      proxy_set_header Upgrade $http_upgrade;
      proxy_set_header Connection $connection_upgrade;
      proxy_request_buffering off;
    }

    location = /healthz {
      proxy_pass http://api/api/v1/health;
      access_log off;
    }
  }
}
```

The lines that cause real incidents:

- **`proxy_http_version 1.1` + `Upgrade`/`Connection` map** for WebSockets. Without them the handshake fails with a `400` or the connection closes immediately after `101`.
- **`client_max_body_size`** must be at least your upload limit, or Nginx returns `413` before FastAPI sees the file. Chapter 11's limit is enforced in the app; the proxy must allow it.
- **`proxy_request_buffering off`** streams uploads instead of buffering a large body to disk first.
- **Timeouts** should be slightly longer than the slowest legitimate request. A report export that takes 90 seconds needs an async job, not a forever timeout.
- **`X-Forwarded-For` / `X-Forwarded-Proto`** let the app log the real client and build correct absolute URLs. Trust them only from your proxy.

### C.3 TLS

For a real domain, use Let's Encrypt with Certbot or a platform-managed certificate:

```bash
# RUN IN: WSL2 (Bash), on the server
sudo certbot --nginx -d api.example.com
sudo certbot renew --dry-run
```

**NOT YET RUN.** For local practice, a self-signed certificate is enough to test the proxy:

```bash
# RUN IN: WSL2 (Bash) with openssl
mkdir -p deploy/certs
openssl req -x509 -nodes -newkey rsa:2048 -days 30 \
  -keyout deploy/certs/privkey.pem \
  -out deploy/certs/fullchain.pem \
  -subj "/CN=localhost"
```

**NOT YET RUN.** Browsers will warn on a self-signed certificate; that is expected locally. Never ship a self-signed certificate to users, and never commit a private key.

### C.4 Validate before deploying

```bash
# RUN IN: WSL2 (Bash)
docker compose -f compose.prod.yaml run --rm nginx nginx -t
```

**NOT YET RUN.** `nginx -t` parses the configuration and checks certificate paths; it catches syntax errors and missing files before the proxy takes traffic.

### C.5 Checkpoint

- [ ] HTTPS redirects from port 80.
- [ ] WebSocket upgrades pass through the proxy.
- [ ] The upload limit matches the app's limit.
- [ ] `nginx -t` passes and the key is not committed.

---
