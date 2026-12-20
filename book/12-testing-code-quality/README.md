# 12 — Testing and Code Quality

**Status:** Topic-based migration complete; validation is in progress.

## Purpose

Build confidence in backend changes through layered tests, reliable isolation, contract/property/browser testing, and consistent quality gates.

## Learning path

| Order | Lesson | Covers |
|---|---|---|
| 1 | [Test strategy and inventory](01-test-strategy-and-inventory.md) | Test pyramid, evidence each layer provides, suite inventory |
| 2 | [pytest unit tests and fixtures](02-pytest-unit-tests-and-fixtures.md) | Arrange/act/assert, parametrization, fixture composition |
| 3 | [Testing database applications](03-testing-database-applications.md) | Isolation strategies, factories, fakes, state leakage |
| 4 | [API, async, and contract tests](04-api-async-and-contract-tests.md) | TestClient/lifespan, auth clients, async tests, contract fuzzing |
| 5 | [Property-based testing](05-property-based-testing.md) | Hypothesis properties, shrinking, invariant design |
| 6 | [Browser end-to-end testing](06-browser-end-to-end-testing.md) | Playwright setup and browser journeys |
| 7 | [Quality gates and CI](07-quality-gates-and-ci.md) | Coverage, Ruff, mypy, pre-commit, CI consistency, flaky tests |
| 8 | [Code review practice](08-code-review-practice.md) | Review criteria, blocking comments, AI-generated changes |
| 9 | [Inherited codebase lab](09-inherited-codebase-lab.md) | Characterization tests and safe refactoring |
| 10 | [Practice and reference](10-practice-and-reference.md) | Usage decisions, production/security guidance, exercises, recall, flashcards |

## Chapter boundary

Earlier chapters introduce pytest and test the Task API. This chapter deepens the testing strategy across the full application lifecycle, including databases, async behavior, contracts, browsers, and inherited systems.

See [the curriculum architecture](../../docs/CURRICULUM-ARCHITECTURE.md) for the authoring rules.
