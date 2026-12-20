# 08 — Authentication, Authorization, and Security

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Protect user identities, sessions, resources, and application data with layered authentication, authorization, and security controls.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Authentication foundations](01-authentication-foundations.md) | Identity model, authentication boundary, password hashing, authentication dependency |
| 2 | [Registration, login, and token lifecycle](02-registration-login-and-token-lifecycle.md) | Registration, verification, login, access tokens, refresh rotation, revocation, reuse detection |
| 3 | [MFA, re-authentication, and OIDC](03-mfa-reauthentication-and-oidc.md) | TOTP MFA, recent re-authentication, OAuth2/OIDC client integration |
| 4 | [Authorization and multi-tenancy](04-authorization-and-multitenancy.md) | RBAC, ABAC, ownership, IDOR prevention, tenant isolation |
| 5 | [Application security and OWASP](05-application-security-and-owasp.md) | Injection, XSS, CSRF, SSRF, uploads, security headers, CORS, rate limiting, dependency hygiene |
| 6 | [Encryption, secrets, privacy, and threat modeling](06-encryption-secrets-privacy-and-threat-modeling.md) | Hashing vs encryption, TLS, secret management, audit, privacy, STRIDE |
| 7 | [Security feature tests](07-security-feature-tests.md) | Authentication test fixtures and security regression tests |
| 8 | [Practice and reference](08-practice-and-reference.md) | Project milestones, common errors, exercises, recall, flashcards, quick reference, resources |

## Chapter boundary

Chapter 07 provides production API foundations. This chapter adds identity and security controls. The P2 secure e-commerce project applies these controls in a realistic application.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
