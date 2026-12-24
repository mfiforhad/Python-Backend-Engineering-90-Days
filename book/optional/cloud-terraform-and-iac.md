# Optional — Cloud and Terraform .IaC)

> **You are here:** Optional → [Book index].../README.md) → **Optional · Cloud and Terraform .IaC)**
>
> **Companion chapter:** [13 — Deployment & DevOps].../13-deployment-devops.md)
>
> **Tier:** 🔵 Optional · **Time:** 8–14 hours · **Prerequisite chapters:** `02`, `13`

## What you will build

A reproducible cloud environment described in Terraform: a network, a managed PostgreSQL database, a container registry, and a containerized app service. You will run `plan` before `apply`, keep state remote with locking, and structure environments with modules — without clicking in a console.

By the end you will be able to:

- Explain infrastructure as code and why it beats console clicks.
- Read a Terraform plan before applying it.
- Manage remote state with locking.
- Use variables, outputs, and modules.
- Keep secrets out of code and state.
- Detect and reconcile drift.

## Why it matters

A console-created environment is undocumented, unreproducible, and impossible to review. IaC makes infrastructure **reviewable like code**: a pull request shows exactly what will change, the same config rebuilds staging and production, and drift becomes visible. It is the deployment discipline from Chapter 13 extended to the whole environment.

> 🌍 **Real-world analogy:** a blueprint versus building by memory. Anyone with the blueprint can rebuild the house, and a change is a marked-up drawing, not a surprise.

## New terms

| Term | Meaning |
|---|---|
| **IaC** | Infrastructure defined in files and applied by a tool |
| **Provider** | Plugin that talks to a cloud API |
| **Resource** | One managed object .network, DB, service) |
| **State** | Terraform's record of what it created |
| **Remote state** | State stored in shared storage |
| **State lock** | Prevents concurrent applies |
| **Module** | Reusable group of resources |
| **Variable / output** | Inputs / exported values |
| **Plan** | Preview of changes |
| **Apply** | Execute the plan |
| **Drift** | Real infrastructure differs from config |
| **Import** | Adopt existing resources into state |

## Before you start

```bash
# RUN IN: Any shell
# Install Terraform .choose one)
winget install Hashicorp.Terraform      # Windows
brew install terraform                 # macOS
```

```bash
# RUN IN: Any shell
terraform version
```

Create:

```text
infra/
├── main.tf
├── variables.tf
├── outputs.tf
├── versions.tf
└── modules/
    └── app/
```

> ⚠️ Without cloud credentials, `plan`/`apply` are `NOT YET RUN`. You can still write and validate config with `terraform validate` and `terraform fmt`. Never commit credentials.

## Part A — 🔵 The workflow

### A.1 init, fmt, validate, plan, apply

```bash
# RUN IN: Any shell
terraform init
terraform fmt -recursive
terraform validate
terraform plan -out=tfplan
terraform show tfplan
terraform apply tfplan
terraform destroy
```

Always read `plan` before `apply`. A `-/+` means destroy-and-recreate — often a database outage if you are not careful.

### A.2 Checkpoint

- [ ] `terraform validate` passes on your config.
- [ ] You can explain what `-/+` in a plan means.

## Part B — 🔵 State

### B.1 Remote state with locking

```hcl
terraform {
  backend "s3" {
    bucket         = "my-tf-state"
    key            = "prod/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "tf-locks"
    encrypt        = true
  }
}
```

- State contains resource ids and sometimes sensitive values; encrypt it and restrict access.
- Locking prevents two applies from corrupting state.
- Never edit state by hand; use `terraform state` commands.

### B.2 Checkpoint

- [ ] State is remote, encrypted, and locked.
- [ ] You know why state must not be committed.

## Part C — 🔵 Variables, modules, environments

### C.1 Variables and outputs

```hcl
variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

output "db_endpoint" {
  value     = aws_db_instance.main.endpoint
  sensitive = true
}
```

### C.2 A small module

```hcl
# modules/app/main.tf
resource "aws_db_instance" "main" {
  identifier        = "${var.name}-db"
  engine            = "postgres"
  instance_class    = var.db_instance_class
  allocated_storage = 20
  username          = var.db_user
  password          = var.db_password
  skip_final_snapshot = false
}
```

Call it per environment with different variables. Do not copy-paste a stack per environment.

### C.3 Checkpoint

- [ ] Staging and production differ only by variables, not by duplicated config.

## Part D — 🔵 Drift, imports, and secrets

### D.1 Drift

If someone changes a resource in the console, `plan` shows a diff. Re-apply to reconcile, or import if the change is intended.

### D.2 Import

```bash
# RUN IN: Any shell
terraform import aws_db_instance.main my-db-identifier
```

### D.3 Secrets

- Never put secrets in `.tf` files or committed `*.tfvars`.
- Use environment variables .`TF_VAR_*`) or a secret manager data source at apply time.
- Mark outputs `sensitive = true`.
- Remember: secrets can still land in state; encrypt and restrict state.

### D.4 Checkpoint

- [ ] No secret appears in your repository.
- [ ] State is encrypted and access-controlled.

## When to use / when not to

**Use IaC when:** more than one environment, a team, audited changes, or reproducible rebuilds.

**Skip it when:** a single throwaway experiment with no lasting value.

## Production considerations

- Plan in CI, apply behind approval.
- Use separate state per environment and per blast radius.
- Pin provider and module versions.
- Tag everything for cost and ownership.
- Prefer managed databases with backups and PITR enabled.
- Treat `destroy` as dangerous; require review.

## Security notes

- Encrypt and lock state; it can contain sensitive values.
- Never commit credentials; use short-lived credentials where possible.
- Least-privilege cloud roles for the CI identity.
- Enable database encryption, backups, and network isolation .private subnets).
- Review plans for security-group and public-access changes specifically.

## Common errors

**1. State conflict** — two applies ran without locking. Enable a lock table; never share unencrypted local state.
**2. Accidental recreate** — a renamed resource shows `-/+`. Use `moved` blocks or import.
**3. Drift surprises** — console edits. Reconcile via `plan`; forbid manual changes.
**4. Secret in state or repo** — plaintext password in a resource. Use a secret manager and encrypted state.
**5. `destroy` wiped production** — no environment separation. Separate state and require approval.

## Practice

### Exercise 1 — Read a plan .20 min)
**Problem:** Write a small config and identify every create/change/destroy in `plan`. Acceptance: a written summary.
<details><summary>Hint 1</summary> `terraform plan -out` then `terraform show`.</details>
<details><summary>Hint 2</summary> Watch for `-/+`.</details>
<details><summary>Full solution</summary> Run the plan; list resources with their symbols; explain one `-/+`. Expected: an accurate summary. Common wrong turn: applying without reading.
</details>

### Exercise 2 — Remote state .30 min)
**Problem:** Configure remote state with locking. Acceptance: `terraform init` uses the backend.
<details><summary>Hint 1</summary> Use an S3 backend with a lock table.</details>
<details><summary>Hint 2</summary> Encrypt the bucket.</details>
<details><summary>Full solution</summary> Use B.1; `init` migrates state. Expected: state stored remotely; a second apply waits on the lock. Common wrong turn: committing `terraform.tfstate`.
</details>

### Exercise 3 — Module for two environments .40 min)
**Problem:** Parameterize one module and call it for staging and production. Acceptance: only variables differ.
<details><summary>Hint 1</summary> Inputs in `variables.tf`, call with different values.</details>
<details><summary>Hint 2</summary> Separate state per environment.</details>
<details><summary>Full solution</summary> Create `modules/app`; call it twice in separate root configs with different `db_instance_class`. Expected: two environments from one module. Common wrong turn: copy-pasting the module per env.
</details>

### Exercise 4 — Import .30 min)
**Problem:** Adopt an existing resource into state. Acceptance: `plan` shows no changes after import.
<details><summary>Hint 1</summary> Match the resource block to the real object first.</details>
<details><summary>Hint 2</summary> `terraform import <addr> <id>`.</details>
<details><summary>Full solution</summary> Write the matching block, import, then `plan` should be clean. Expected: no diff. Common wrong turn: importing with mismatched config, causing a recreate.
</details>

### Exercise 5 — Secrets .20 min)
**Problem:** Keep a database password out of the repo. Acceptance: no secret in `git grep`.
<details><summary>Hint 1</summary> Use `TF_VAR_` env vars or a secret manager data source.</details>
<details><summary>Hint 2</summary> Mark sensitive outputs.</details>
<details><summary>Full solution</summary> Pass `TF_VAR_db_password` at apply time; add `sensitive = true` to outputs; `git grep -i password` finds nothing. Expected: clean repo. Common wrong turn: a committed `terraform.tfvars` with the password.
</details>

## Active recall

1. What is IaC, and why is it reviewable?
2. What does `plan` show?
3. What does `-/+` mean?
4. Why remote state?
5. What does state locking prevent?
6. Why must state not be committed?
7. What is a module?
8. How do environments differ with one module?
9. What is drift?
10. What is `terraform import`?
11. How do you keep secrets out of code?
12. Can secrets still appear in state?
13. What should require approval in CI?
14. Why pin provider versions?
15. Why is `destroy` dangerous?
16. What database features should IaC enable?

## Flashcards

| # | Front | Back |
|---|---|---|
| 1 | IaC | Infrastructure defined in files |
| 2 | Provider | Plugin for a cloud API |
| 3 | Resource | One managed object |
| 4 | State | Terraform's record of resources |
| 5 | Remote state | Shared, encrypted state store |
| 6 | State lock | Prevents concurrent applies |
| 7 | Module | Reusable resource group |
| 8 | Variable | Input to config |
| 9 | Output | Exported value |
| 10 | Plan | Preview of changes |
| 11 | Apply | Execute the plan |
| 12 | `-/+` | Destroy and recreate |
| 13 | Drift | Real infra differs from config |
| 14 | Import | Adopt existing resource |
| 15 | `moved` block | Rename without recreate |
| 16 | Sensitive output | Hidden in CLI output |
| 17 | tfvars | Variable values file |
| 18 | Provider pin | Reproducible versions |
| 19 | Destroy | Tears down resources |
| 20 | Plan in CI | Review before apply |

## Spaced repetition

| Day | Action |
|---|---|
| 1 | Validate and read a plan. |
| 3 | Set up remote state. |
| 7 | Build a module and call it twice. |
| 14 | Import a resource and get a clean plan. |
| 30 | Run a drift check. |
| 60 | Review secrets handling end to end. |

## Further resources

| Resource | Teaches | Difficulty |
|---|---|---|
| [Terraform Docs].https://developer.hashicorp.com/terraform/docs) | Core workflow | Medium |
| [Terraform Best Practices].https://www.terraform-best-practices.com/) | Structure | Medium |
| [AWS/GCP/Azure provider docs].https://registry.terraform.io/) | Resources | Medium |

## Quick reference

| Need | Command |
|---|---|
| Init | `terraform init` |
| Format | `terraform fmt -recursive` |
| Validate | `terraform validate` |
| Preview | `terraform plan -out=tfplan` |
| Apply | `terraform apply tfplan` |
| Import | `terraform import <addr> <id>` |
| Drift | `terraform plan -refresh-only` |
| Destroy | `terraform destroy` |

## Next

Return to the [book index].../README.md), or continue to [Secrets, Vault, and KMS].secrets-vault-and-kms.md).
