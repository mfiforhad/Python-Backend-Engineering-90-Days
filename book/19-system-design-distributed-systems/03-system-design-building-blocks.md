# 19.3 — System Design Building Blocks

Choose databases, queues, caches, object stores, search, and other components by requirements.

## Part C — 🟡 Building blocks

### C.1 The catalog

| Block | Purpose | Examples |
|---|---|---|
| **DNS** | Resolve names, route traffic | Route 53, Cloudflare |
| **CDN** | Cache content near users | CloudFront, Cloudflare |
| **Load balancer** | Distribute traffic, health checks | Nginx, ALB, HAProxy |
| **API gateway** | Auth, routing, quotas, observability | Kong, AWS API Gateway |
| **Service discovery** | Find instances | Consul, Kubernetes DNS |
| **Cache** | Reduce latency and DB load | Redis, Memcached |
| **Queue / broker** | Async work, decoupling | RabbitMQ, Kafka, SQS |
| **Relational DB** | Transactional source of truth | PostgreSQL |
| **Search** | Full-text and facets | OpenSearch, Elasticsearch |
| **Object storage** | Files and blobs | S3, GCS |
| **Observability** | Know what is happening | Prometheus, Grafana, OTel |

### C.2 Choose the simplest that meets the requirement

- A relational database is the default source of truth. Add caches, queues, and search when a measured need appears (D6).
- PostgreSQL full-text search (Chapter 11) before Elasticsearch.
- A PostgreSQL `SKIP LOCKED` queue (Chapter 10) before Kafka.
- A modular monolith (Chapter 18) before microservices.

Every added block is a new failure mode, a new deployment, and a new thing to monitor. Justify each.

### C.3 Checkpoint

- [ ] You can map a requirement to a building block.
- [ ] You justify each block with a measured or stated need.
- [ ] You prefer the simplest tool that meets the requirement.

---
