# 08.6 — Encryption, Secrets, Privacy, and Threat Modeling

Distinguish hashing from encryption, protect secrets, audit sensitive actions, consider privacy, and threat-model with STRIDE.

## Part D — Encryption, secrets, privacy, audit, and threat modeling

### D.1 Encoding vs hashing vs encryption

| Operation | Reversible? | Purpose | Example |
|---|---|---|---|
| **Encoding** | Yes, no key | Representation | Base64, URL encoding |
| **Hashing** | No | Integrity, password storage | SHA-256, Argon2 |
| **Encryption** | Yes, with key | Confidentiality | AES-GCM, TLS |

Base64 is not security. SHA-256 is not password storage. Encryption is not a password hash. Using the wrong one is a common and serious mistake.

### D.2 Symmetric, asymmetric, and TLS

- **Symmetric** (AES-GCM): one key encrypts and decrypts. Fast; use for data at rest and field-level encryption.
- **Asymmetric** (RSA, ECC): a public key encrypts or verifies, a private key decrypts or signs. Use for key exchange and signatures.
- **TLS** combines both: asymmetric handshake, symmetric session keys. It protects data **in transit**.

Use authenticated encryption (AES-GCM or ChaCha20-Poly1305), never a bare block cipher mode such as ECB. Never build your own crypto; use `cryptography`’s high-level recipes.

### D.3 Encryption at rest, in transit, and at the field level

- **In transit:** HTTPS everywhere, HSTS, secure cookies.
- **At rest:** disk/volume encryption and encrypted backups.
- **Field level:** encrypt only the fields that need it (for example a phone number or a government ID), with a key from a KMS. Field-level encryption complicates search and indexing; do not encrypt everything by reflex.
- **Passwords are never encrypted.** They are hashed.
- **Card data is never stored.** Use a payment provider’s hosted fields or tokens; the card number never touches your server. This keeps you out of most of PCI DSS scope.

### D.4 Secrets management

Environment variables are the minimum, not the finish line:

- `.env` is convenient locally and dangerous when committed, copied into images, or printed in logs.
- `SecretStr` hides values in reprs and logs:

```python
secret_key: SecretStr = Field(default=SecretStr(DEFAULT_DEV_SECRET), min_length=32)
```

- In production use a secrets manager (AWS Secrets Manager, GCP Secret Manager, Azure Key Vault, HashiCorp Vault) and inject at runtime.
- Rotate keys on a schedule and after any suspected exposure. Keep a key id (`kid`) so old tokens can be verified during an overlap window.
- Never put secrets in Docker image layers, frontend bundles, mobile apps, or query strings.
- Add a pre-commit hook and CI secret scanner.

### D.5 Keeping secrets out of Git and logs

- Add `.env` to `.gitignore`; commit only `.env.example` with placeholders.
- If a secret is committed, **rotate it**; deleting the commit is not enough.
- Do not log `Authorization`, cookies, passwords, reset tokens, or full request bodies.
- The development email outbox is the one deliberate exception; it is disabled for production bodies.
- Scrub secrets from error trackers and traces.

### D.6 Audit logging

Authentication events are evidence. The `audit_logs` table records `action`, `outcome`, `user_id`, the request id, IP, user agent, and a JSON detail:

```python
def record_audit(
    db: Session,
    *,
    action: str,
    outcome: str,
    user_id: Any = None,
    request: Request | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    request_id = getattr(request.state, "request_id", None) if request is not None else None
    db.add(
        AuditLog(
            user_id=user_id,
            action=action,
            outcome=outcome,
            request_id=request_id,
            ip=request.client.host if request and request.client else None,
            user_agent=(request.headers.get("user-agent") or "")[:255] if request else None,
            detail=detail,
        )
    )
```

This chapter audits `user.register`, `email.verify`, `auth.login`, `auth.refresh`, `auth.refresh_reuse`, `auth.logout`, `password.forgot`, and `password.reset`.

Rules:

- Append-only; do not let normal users edit or delete audit rows.
- Do not store secrets in `detail`.
- Include a request id and timestamp so logs can be correlated.
- Set a retention period and protect the table with least privilege.
- Alert on refresh reuse, repeated lockouts, and admin changes.

### D.7 Privacy basics

- **PII** is any data that identifies a person. Collect the minimum.
- **Data minimization:** do not collect a phone number “just in case.”
- **Retention:** define how long you keep logs, tokens, and accounts; delete on schedule.
- **Erasure:** support account deletion and remove or anonymize related PII, while keeping legally required records.
- **Access:** only staff who need PII should query it; log those queries.
- **Never store card data.** Use tokens from the payment provider.
- **Do not put PII in URLs** (they end up in logs and referrers).

### D.8 Threat modeling with STRIDE

Threat modeling is a short, structured conversation before code. For the login flow:

| STRIDE | Threat | Mitigation |
|---|---|---|
| **Spoofing** | attacker pretends to be a user | Argon2, MFA, verified email |
| **Tampering** | alter a JWT or token | signature verification, hashed tokens, TLS |
| **Repudiation** | deny doing an action | audit log with request id |
| **Information disclosure** | enumerate emails, leak tokens | generic errors, no token logs, `no-store` |
| **Denial of service** | credential stuffing, lockout abuse | rate limit, backoff, edge protection |
| **Elevation of privilege** | change `role` or `owner_id` | server-side role, mass-assignment guards |

Ask four questions for each feature:

1. What are we building? (a login flow, a reset flow, an export)
2. What can go wrong? (walk STRIDE)
3. What are we going to do about it? (a concrete control)
4. Did we do a good job? (tests, review, monitoring)

### Checkpoint D

- [ ] You can explain encoding vs hashing vs encryption without notes.
- [ ] `SECRET_KEY` comes from the environment and is hidden by `SecretStr`.
- [ ] No secret is committed; `.env` is ignored.
- [ ] Auth events appear in `audit_logs`.
- [ ] You can name the PII you store and the retention rule.
- [ ] You can run STRIDE on the password-reset flow.

### Active recall — Part D

**Basic (5)**
1. Why is Base64 not encryption?
2. When would you use symmetric vs asymmetric encryption?
3. Why are passwords hashed rather than encrypted?
4. What does a KMS protect that an environment variable does not?
5. What should you do first after committing a secret?

**Conceptual (5)**
6. Why is an append-only audit log more useful than ordinary application logs?
7. What is data minimization?
8. What is the STRIDE threat for changing a `role` field?
9. Why should card numbers never reach your server?
10. What is the difference between encryption at rest and in transit?

**Coding (3)**
11. Write a `SecretStr` setting and show how to pass its value to a library without logging it.
12. Write the `record_audit` call for a failed login; include the request so IP and request id are captured.
13. Build a four-row STRIDE table for the password-reset flow.

**Real-world scenario (2)**
14. A database backup is copied to a laptop and the laptop is lost. Which controls still protect the data, and which do not?
15. A developer commits `.env` and pushes. What is the first action, and why is deleting the commit insufficient?

**Explain it to a child (1)**
16. How would you explain encryption to a 10-year-old?

### Production considerations — Part D

- Use a managed KMS and rotate keys with a documented overlap window.
- Encrypt backups and test restore; an unreadable backup is not a backup.
- Keep audit logs in a separate, restricted store with retention and alerting.
- Document data flows and a retention schedule; privacy is an engineering requirement.
- Review third-party processors and their data handling.
- Run tabletop exercises for credential leaks and token theft.

### Security notes — Part D

- Never log decrypted secrets or PII.
- Never store encryption keys beside the encrypted data.
- Never use a static IV/nonce with AES-GCM.
- Do not assume “internal” traffic is safe; encrypt service-to-service too.
- Deleting a row is not always erasure if backups and logs retain it; document the policy.
