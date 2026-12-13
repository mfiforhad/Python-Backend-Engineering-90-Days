# Appendix D — Curated Resource Library

> **You are here:** Reference → [Book index](../README.md) → **Appendix D · Curated Resource Library**
>
> **Use for:** going deeper without drowning. Each entry says what it teaches, why it helps, and its difficulty. Prefer the official docs for syntax and the references below for judgment.

## Learn and roadmaps

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [roadmap.sh/backend](https://roadmap.sh/backend) | The whole backend landscape | A map of what exists, to plan gaps | Easy |
| [System Design Primer](https://github.com/donnemartin/system-design-primer) | Design fundamentals | The classic interview companion | Medium |
| [System Design 101](https://github.com/ByteByteGoHq/system-design-101) | Visual system design | Fast intuition with diagrams | Easy |
| [awesome-system-design-resources](https://github.com/ashishps1/awesome-system-design-resources) | Curated design reading | Jump-start deeper study | Medium |
| [The Twelve-Factor App](https://12factor.net/) | Operable services | Config, logs, disposability | Easy |
| [Google SRE Book](https://sre.google/sre-book/table-of-contents/) | SLOs, error budgets, on-call | Defines what "production" means | Medium |

## Python

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Python Docs](https://docs.python.org/3/) | The language | Authoritative answers | Easy–Medium |
| [Real Python](https://realpython.com/) | Practical Python | Tutorials that explain the why | Easy |
| [Python asyncio](https://docs.python.org/3/library/asyncio.html) | Async primitives | The source for the event loop | Medium |
| [uv](https://docs.astral.sh/uv/) | Environment and deps | Fast, reproducible setups | Easy |
| [Ruff](https://docs.astral.sh/ruff/) | Linting and formatting | One tool, fast feedback | Easy |
| [mypy](https://mypy.readthedocs.io/) | Static typing | Catches whole classes of bugs | Medium |

## FastAPI and Pydantic

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [FastAPI Docs](https://fastapi.tiangolo.com/) | The framework | Start here, always | Easy |
| [FastAPI Advanced](https://fastapi.tiangolo.com/advanced/) | DI, lifespan, security | The patterns real apps need | Medium |
| [Pydantic Docs](https://docs.pydantic.dev/) | Validation and settings | The contract layer | Easy–Medium |
| [fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices) | Project layout | A sane default structure | Medium |
| [fastapi-tips](https://github.com/Kludex/fastapi-tips) | Sharp edges | Avoid common traps | Medium |
| [full-stack-fastapi-template](https://github.com/fastapi/full-stack-fastapi-template) | A real template | See it assembled | Medium |
| [awesome-fastapi](https://github.com/mjhea0/awesome-fastapi) | The ecosystem | Find extensions and examples | Easy |

## Databases

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [PostgreSQL Docs](https://www.postgresql.org/docs/current/) | The database | The definitive reference | Medium |
| [PostgreSQL Tutorial](https://www.postgresql.org/docs/current/tutorial.html) | Guided basics | Structured first pass | Easy |
| [Use The Index, Luke!](https://use-the-index-luke.com/) | Indexing and SQL performance | The best free index guide | Medium |
| [SQLBolt](https://sqlbolt.com/) | SQL practice | Interactive drills | Easy |
| [PostgreSQL Exercises](https://pgexercises.com/) | Query practice | Learn by solving | Easy–Medium |
| [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/) | The ORM | Async, typing, patterns | Medium |
| [Alembic](https://alembic.sqlalchemy.org/) | Migrations | Expand–contract in practice | Medium |
| [explain.dalibo.com](https://explain.dalibo.com/) | Query plans | Visualize `EXPLAIN` | Easy |
| [PgBouncer](https://docs.pgbouncer.org/) | Connection pooling | Transaction pooling caveats | Medium |

## Security

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [OWASP Top 10](https://owasp.org/www-project-top-ten/) | The top risks | A checklist you can act on | Easy |
| [OWASP Cheat Sheets](https://cheatsheetseries.owasp.org/) | Concrete defenses | Copy the safe default | Medium |
| [PortSwigger Web Security Academy](https://portswigger.net/web-security) | Hands-on attacks | Learn offense to defend | Medium–Hard |
| [JWT.io](https://jwt.io/) | Token structure | Decode and inspect | Easy |
| [PyJWT](https://pyjwt.readthedocs.io/) | JWT in Python | Correct claims and verification | Easy |
| [Cryptography](https://cryptography.io/en/latest/) | Crypto primitives | Stop rolling your own | Medium |
| [HashiCorp Vault](https://developer.hashicorp.com/vault/docs) | Secret management | The production answer for secrets | Medium |
| [gitleaks](https://github.com/gitleaks/gitleaks) | Secret scanning | Catch leaks before commit | Easy |

## Async, jobs, and messaging

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Celery](https://docs.celeryq.dev/) | Task queues | The Python default | Medium |
| [Redis](https://redis.io/docs/latest/) | Cache and data structures | Caching, limits, Pub/Sub | Easy–Medium |
| [RabbitMQ](https://www.rabbitmq.com/docs) | Brokers and routing | Work queues and DLQs | Medium |
| [Kafka](https://kafka.apache.org/documentation/) | Durable event logs | Replay and streams | Hard |
| [HTTPX](https://www.python-httpx.org/) | HTTP client | Async fan-out with timeouts | Easy |
| [Tenacity](https://tenacity.readthedocs.io/) | Retries | Backoff without bugs | Easy |
| [microservices.io patterns](https://microservices.io/patterns/) | Outbox, saga, gateway | The canonical catalog | Medium |

## Testing

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [pytest](https://docs.pytest.org/) | Testing | Fixtures, parametrization | Easy |
| [Playwright Python](https://playwright.dev/python/) | Browser tests | Real end-to-end checks | Medium |
| [Testcontainers](https://testcontainers-python.readthedocs.io/) | Real dependencies | Postgres in tests via Docker | Medium |
| [Factory Boy](https://factoryboy.readthedocs.io/) | Test data | Factories instead of fixtures | Easy |
| [Faker](https://faker.readthedocs.io/) | Fake data | Realistic values | Easy |
| [pre-commit](https://pre-commit.com/) | Local checks | Catch issues before CI | Easy |

## DevOps and observability

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Docker](https://docs.docker.com/) | Containers | Build and run consistently | Easy–Medium |
| [Nginx](https://nginx.org/en/docs/) | Reverse proxy and TLS | The edge in practice | Medium |
| [GitHub Actions](https://docs.github.com/en/actions) | CI/CD | Automate quality gates | Easy |
| [Let's Encrypt](https://letsencrypt.org/docs/) | TLS certificates | HTTPS without cost | Easy |
| [OpenTelemetry](https://opentelemetry.io/docs/) | Traces, metrics, logs | Vendor-neutral telemetry | Medium |
| [Prometheus](https://prometheus.io/docs/) | Metrics | Scrape and alert | Medium |
| [Grafana](https://grafana.com/docs/) | Dashboards | Make metrics visible | Easy |
| [Sentry](https://docs.sentry.io/) | Error tracking | Find production errors fast | Easy |
| [Terraform](https://developer.hashicorp.com/terraform/docs) | Infrastructure as code | Reproducible cloud | Medium–Hard |

## Performance and load

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Locust](https://locust.io/) | Load testing in Python | Write scenarios as code | Easy |
| [k6](https://k6.io/docs/) | Open-model load testing | Realistic concurrency | Medium |
| [py-spy](https://github.com/benfred/py-spy) | Profiling | Find hot functions without code changes | Easy |
| [Scalene](https://github.com/plasma-umass/scalene) | CPU/GPU/memory profiling | Line-level insight | Medium |

## Diagrams and learning tools

| Resource | Teaches | Why it helps | Difficulty |
|---|---|---|---|
| [Excalidraw](https://excalidraw.com/) | Sketch diagrams | Fast architecture sketching | Easy |
| [draw.io](https://www.drawio.com/) | Diagrams | Precise, exportable | Easy |
| [dbdiagram.io](https://dbdiagram.io/) | ER diagrams | Schema visualization | Easy |
| [Anki](https://apps.ankiweb.net/) | Spaced repetition | Retain what you learn | Easy |
| [Obsidian](https://obsidian.md/) | Notes | Link ideas into a vault | Easy |

## How to use this list

1. Read the official docs for syntax; use these resources for judgment and depth.
2. Pick **one** resource per topic; breadth without depth is a trap.
3. When a resource conflicts with the chapter, prefer the chapter's tested command and note the difference.
