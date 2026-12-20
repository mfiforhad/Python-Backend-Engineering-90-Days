# 17.6 — Backup Security, Retention, and Ransomware

Protect backups with separation, encryption, immutability, retention, and failure detection.

## Part F — 🟡 Backup security, retention, and ransomware

### F.1 The 3-2-1 rule

- **3** copies of the data (production + at least two backups).
- **2** different storage types or providers.
- **1** copy off-site / in a separate account or region.

A backup on the same disk, host, or cloud account as production is not a backup against account compromise. An attacker with the production credential can delete it.

### F.2 Encryption and access

- **Encrypt at rest and in transit.** The backup contains every secret, message, and personal record.
- Use a **separate key** from application data so a compromised app key does not open the backup.
- Store backups with **least privilege**: a backup writer that can write but not list/delete, and a restore reader used only during drills.
- **Audit every read.** Restoring is rare; an unusual backup read is a signal.
- Never log backup credentials or embed them in scripts committed to Git.

### F.3 Immutable storage

Ransomware specifically hunts backups. Modern protection is storage that cannot be overwritten or deleted for a retention window:

- **S3 Object Lock** in compliance or governance mode.
- **Azure Blob immutable storage** and **GCS retention policies / bucket lock**.
- **WORM** tape or a managed immutable backup vault.

An immutable copy means even a stolen admin key cannot erase history before the lock expires. Pair it with a separate account/region so the blast radius of one compromised credential is small.

### F.4 Retention tiers

```markdown
# FILE: deploy/dr/retention.md
- Daily: 14 days (fast restore, recent mistakes)
- Weekly: 12 weeks (monthly-ish coverage)
- Monthly: 12 months (compliance, audits)
- Yearly: 7 years (regulatory, if applicable)
- Legal hold: override expiry until released by legal
```

Retention is a policy with a deletion process you **test**. A policy nobody executes grows cost; an unmonitored expiry deletes evidence. Test both directions: that old backups expire, and that held backups do not.

### F.5 Detect silent backup failure

The dangerous failure is the backup that stopped working two months ago. Monitor:

- Age of the newest successful backup.
- `pg_stat_archiver.failed_count` and last archived WAL.
- Size trend (a sudden drop means the dump changed or truncated).
- A **synthetic restore** on a schedule (see game day).

Alert when "newest good backup" exceeds RPO plus margin.

### F.6 Checkpoint

- [ ] 3-2-1 is satisfied, with one off-site copy.
- [ ] Backups are encrypted with a separate key and least-privilege access.
- [ ] At least one copy is immutable for the retention window.
- [ ] Retention tiers and a tested deletion process exist.
- [ ] A monitor alerts on stale or failed backups.

---
