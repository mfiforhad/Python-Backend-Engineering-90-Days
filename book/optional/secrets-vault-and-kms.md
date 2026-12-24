# Optional — Secrets, Vault, and KMS

> **You are here:** Optional → [Book index](../README.md) → **Optional · Secrets, Vault, and KMS**
>
> **Companion chapter:** [08 — Auth, Authorization & Security](../08-auth-authorization-security/README.md)
>
> **Tier:** 🔵 Optional · **Time:** 6–10 hours · **Prerequisite chapters:** `08`, `13`

## What you will build

A secret-management plan and a working local Vault lab: store and read a secret, issue a short-lived database credential, rotate a secret without downtime, and audit access. You will also learn envelope encryption with a cloud KMS and why `.env` files are not a production strategy.

By the end you will be able to:

- Distinguish configuration from secrets.
- Explain why `.env` files fail at team scale.
- Use Vault KV and dynamic database credentials.
- Apply envelope encryption with a KMS.
- Rotate secrets with grace and no downtime.
- Audit and least-privilege secret access.

## Why it matters

A leaked secret is a breach. `.env` files get copied into chats, committed by accident, and shared with no audit trail. Production needs secrets that are **access-controlled, auditable, rotatable, and never in code**. This chapter is the difference between "we have a password somewhere" and "we can prove who read it, and rotate it in minutes".

> 🌍 **Real-world analogy:** a bank vault with a ledger (Vault + audit) versus a key under the doormat (`.env` in a repo).

## New terms

| Term | Meaning |
|---|---|
| **Config** | Non-secret settings (URLs, ports, feature flags) |
| **Secret** | Credential or key that grants access |
| **Vault** | Secret manager with leases and audit |
| **KMS** | Key Management Service for encryption keys |
| **Envelope encryption** | Encrypt data with a data key, data key with a KMS key |
| **Dynamic secret** | Short-lived credential generated on demand |
| **Lease / TTL** | Lifetime of a secret before it expires |
| **Rotation** | Replacing a secret periodically |
| **Grace period** | Window where old and new secrets both work |
| **Sealed secret** | Encrypted secret safe to commit (e.g., SOPS/Sealed Secrets) |
| **Audit log** | Record of who accessed which secret |

## Before you start

```bash
# RUN IN: Docker — local Vault
docker run -d --name vault -p 8200:8200 \
  -e VAULT_DEV_ROOT_TOKEN_ID=root \
  hashicorp/vault:1.17
export VAULT_ADDR=http://localhost:8200
export VAULT_TOKEN=root
vault status
```

> ⚠️ Dev-mode Vault is in-memory and unsealed. Production Vault needs storage, TLS, and unsealing. Without Docker, this lab is `NOT YET RUN`.

## Part A — 🔵 Config vs secrets

### A.1 The line

| Belongs in config | Belongs in a secret store |
|---|---|
| `DATABASE_HOST` | `DATABASE_PASSWORD` |
| `LOG_LEVEL` | Signing keys |
| Feature flags | API tokens |
| Public URLs | Private keys |

Configuration can live in `.env` locally. Secrets in production come from a manager, injected at runtime, never baked into an image.

### A.2 Why `.env` fails at scale

- No audit: you cannot tell who read it.
- No rotation: changing it means redeploying everywhere.
- Easy to leak: commits, screenshots, chat.
- No least privilege: everyone with the file has every secret.

### A.3 Checkpoint

- [ ] You can classify five settings as config vs secret.

## Part B — 🔵 Vault basics

### B.1 KV store

```bash
# RUN IN: Any shell (Vault CLI)
vault kv put secret/app db_password=s3cr3t api_key=abc123
vault kv get secret/app
vault kv get -field=db_password secret/app
```

Read from Python with a short-lived token:

```python
import hvac

client = hvac.Client(url="http://localhost:8200", token=os.environ["VAULT_TOKEN"])
secret = client.secrets.kv.v2.read_secret_version(path="app")["data"]["data"]
db_password = secret["db_password"]
```

### B.2 Dynamic database credentials

```bash
# RUN IN: Any shell (Vault CLI)
vault secrets enable database
vault write database/config/appdb \
  plugin_name=postgresql-database-plugin \
  connection_url="postgresql://{{username}}:{{password}}@db:5432/app" \
  allowed_roles="app-role" \
  username="vault" password="vaultpass"
vault write database/roles/app-role \
  db_name=appdb creation_statements="CREATE ROLE \"{{name}}\" LOGIN PASSWORD '{{password}}' VALID UNTIL '{{expiration}}';" \
  default_ttl="1h" max_ttl="24h"
vault read database/creds/app-role
```

The app gets a unique, short-lived database user. No shared long-lived password.

### B.3 Audit

```bash
# RUN IN: Any shell (Vault CLI)
vault audit enable file file_path=/vault/logs/audit.log
```

Every read is logged with the identity and path. This is the accountability `.env` cannot give you.

### B.4 Checkpoint

- [ ] A secret is read via the API, not hard-coded.
- [ ] A dynamic credential expires on its own.

## Part C — 🔵 KMS and envelope encryption

### C.1 Envelope encryption

```mermaid
flowchart LR
    A[Plaintext] --> B[Encrypt with data key]
    B --> C[Ciphertext]
    D[Data key] --> E[Encrypt with KMS key]
    E --> F[Wrapped data key]
    C --> G[Store ciphertext + wrapped key]
```

*Figure C.1 — encrypt data locally with a data key; wrap the data key with a KMS key.*

Why: the KMS key never leaves the service, you can rotate the data key cheaply, and decrypt access is audited.

### C.2 Pseudocode

```python
data_key = kms.generate_data_key()
ciphertext = aes_gcm_encrypt(plaintext, data_key.plaintext)
wrapped = data_key.ciphertext_blob          # store this, not the plaintext key
# later
data_key = kms.decrypt(wrapped)
plaintext = aes_gcm_decrypt(ciphertext, data_key.plaintext)
```

### C.3 Checkpoint

- [ ] You can explain why you encrypt data with a data key, not the KMS key directly.

## Part D — 🔵 Rotation and grace

### D.1 Dual-secret rotation

1. Create the new secret; both old and new are valid.
2. Deploy readers that try the new secret and fall back to the old.
3. Confirm no readers use the old one.
4. Revoke the old secret.

This avoids downtime and a hard cutover.

### D.2 Checkpoint

- [ ] You can rotate a secret with both versions valid during a grace period.

## When to use / when not to

**Use a secret manager when:** a team, production, compliance/audit needs, or many services.

**A plain `.env` is fine when:** local development with non-sensitive, disposable values.

## Production considerations

- TLS to the secret store; authenticate services with workload identity, not static tokens.
- Short TTLs and dynamic credentials where possible.
- Audit logs shipped and monitored.
- Break-glass procedure with its own audit.
- Cache secrets in memory briefly; do not log them.
- Plan rotation drills like backups.

## Security notes

- Never commit secrets; enable secret scanning (gitleaks).
- Least privilege: each service reads only its paths.
- Encrypt state and backups; secrets can leak into both.
- Do not log secret values, tokens, or full request bodies.
- Rotate on any suspected exposure, not just on schedule.

## Common errors

**1. Secret in the repo** — a committed `.env`. Rotate it immediately; add scanning; purge history.
**2. Everyone has the root token** — no least privilege. Issue scoped tokens per service.
**3. Rotation causes an outage** — hard cutover. Use a grace period with dual validity.
**4. Secret in logs** — request bodies or config dumps. Redact at the logger.
**5. KMS key confused with data key** — encrypting gigabytes directly with the KMS key. Use envelope encryption.

## Practice

### Exercise 1 — Read from Vault (25 min)
**Problem:** Store and read a secret via the API. Acceptance: the app gets the value without hard-coding.
<details><summary>Hint 1</summary> Use the hvac client.</details>
<details><summary>Hint 2</summary> Read `data.data`.</details>
<details><summary>Full solution</summary> Use B.1. Expected: the secret is read at runtime. Common wrong turn: hard-coding the dev root token in code.
</details>

### Exercise 2 — Dynamic DB creds (40 min)
**Problem:** Issue a short-lived database credential. Acceptance: the credential expires.
<details><summary>Hint 1</summary> Enable the database engine and a role.</details>
<details><summary>Hint 2</summary> Set `default_ttl`.</details>
<details><summary>Full solution</summary> Use B.2. Expected: a unique user that invalidates after TTL. Common wrong turn: a shared static password.
</details>

### Exercise 3 — Envelope encryption (35 min)
**Problem:** Encrypt data with a data key wrapped by KMS. Acceptance: decrypt restores plaintext.
<details><summary>Hint 1</summary> Generate a data key; encrypt locally; store the wrapped key.</details>
<details><summary>Hint 2</summary> Use AES-GCM.</details>
<details><summary>Full solution</summary> Use C.2. Expected: round-trip success. Common wrong turn: storing the plaintext data key.
</details>

### Exercise 4 — Rotation with grace (35 min)
**Problem:** Rotate a secret with both valid, then revoke the old. Acceptance: no failed reads during rotation.
<details><summary>Hint 1</summary> Dual-validity window.</details>
<details><summary>Hint 2</summary> Readers prefer new, fall back to old.</details>
<details><summary>Full solution</summary> Use D.1. Expected: continuous availability. Common wrong turn: revoking the old secret first.
</details>

### Exercise 5 — Audit (20 min)
**Problem:** Prove a secret read appears in the audit log. Acceptance: the log shows path and identity.
<details><summary>Hint 1</summary> Enable file audit.</details>
<details><summary>Hint 2</summary> Read a secret, then inspect the log.</details>
<details><summary>Full solution</summary> Enable audit, read, and grep the log. Expected: an entry with the token identity and path. Common wrong turn: dev mode with no audit enabled.
</details>

## Active recall

1. Config vs secret?
2. Why does `.env` fail at team scale?
3. What is Vault KV?
4. What is a dynamic secret?
5. What is a lease?
6. How do you audit secret access?
7. What is envelope encryption?
8. Why not encrypt data directly with the KMS key?
9. What is a wrapped data key?
10. How do you rotate without downtime?
11. What is a grace period?
12. What is least privilege for secrets?
13. How are secrets injected in CI?
14. Why scan for committed secrets?
15. What do you do after a leak?
16. Why are backups and state risky?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | Config | Non-secret settings |
| 2 | Secret | Credential or key |
| 3 | Vault | Secret manager with audit |
| 4 | KMS | Key management service |
| 5 | Dynamic secret | Short-lived on-demand credential |
| 6 | Lease | Secret lifetime |
| 7 | Rotation | Replacing a secret |
| 8 | Grace period | Old and new both valid |
| 9 | Envelope encryption | Data key wrapped by KMS key |
| 10 | Data key | Key that encrypts the data |
| 11 | Wrapped key | Data key encrypted by KMS |
| 12 | Audit log | Who read which secret |
| 13 | Least privilege | Per-service scoped access |
| 14 | Sealed secret | Encrypted, commit-safe |
| 15 | SOPS | File encryption tool |
| 16 | gitleaks | Secret scanner |
| 17 | Break-glass | Emergency access, audited |
| 18 | Workload identity | Service auth without static token |
| 19 | Redaction | Remove secrets from logs |
| 20 | Leak response | Rotate immediately, scan, purge |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Store and read a secret. |
| 3 | Issue a dynamic DB credential. |
| 7 | Do an envelope-encryption round trip. |
| 14 | Rotate with a grace period. |
| 30 | Enable audit and inspect access. |
| 60 | Run a leak-response drill. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Vault Docs](https://developer.hashicorp.com/vault/docs) | KV, leases, audit | Medium |
| [AWS KMS](https://docs.aws.amazon.com/kms/) | Envelope encryption | Medium |
| [OWASP Secrets](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html) | Practices | Easy |

## Quick reference

| Need | Tool |
|---|---|
| Store/read secret | Vault KV |
| Short-lived DB creds | Vault database engine |
| Encrypt data | KMS data key + AES-GCM |
| Rotate | Dual-validity grace |
| Audit | Vault audit device |
| Scan commits | gitleaks |
| CI injection | OIDC + secret manager |

## Next

Return to the [book index](../README.md), or continue to [Kubernetes concepts](kubernetes-concepts.md).
