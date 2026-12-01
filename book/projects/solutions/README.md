# Reference Solutions

This folder is intentionally empty. It is a **planned** location for reference solutions, not a work queue.

## Publish gate

A solution is added only after all four steps happen:

1. The project specification is published.
2. Its acceptance tests are written and published.
3. Learners get an independent attempt window.
4. The acceptance tests are frozen.

Only then does the reference solution land here. Do not add a solution before its spec and acceptance tests exist, and do not publish one while the acceptance tests are still changing.

## Current status

| Project | Spec | Acceptance tests | Attempt window | Solution |
|---|---|---|---|---|
| M3 Booking system | Published | Published | Open | Not published |
| M4 Wallet and ledger | Published | Published | Open | Not published |

M1, M2, and M5–M7 have no spec yet, so they have no solution either.

## Naming

Use one folder per project, named after the spec, for example:

```text
solutions/
└── M3-booking-system/
    ├── README.md
    └── (code)
```

Each solution folder starts with a `README.md` that states the spec version and the acceptance tests it targets.
