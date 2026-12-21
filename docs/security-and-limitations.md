# Security, Safety and Limitations

## 1. Current safety posture

- The recovery engine is configured with `DRY_RUN = True`.
- The script writes recovery decisions to a report and prints that no Kubernetes resources were modified.
- Dependency timeout is explicitly mapped to `DO_NOT_RESTART`.
- A process crash is checked against Kubernetes restart and readiness state.
- The project uses sample workloads and synthetic failure modes.

## 2. Credentials and secrets

Never commit:
- Kubernetes config files (for example, `~/.kube/config`);
- GitHub tokens or browser/device codes;
- `.env` files containing credentials;
- private keys, certificates or cloud credentials.

The repository `.gitignore` excludes common local secret and environment files. `.gitignore` does not remove a secret that was already committed; rotate any exposed credential and remove it from Git history if that ever happens.

## 3. Kubernetes permissions

A future in-cluster controller should use a dedicated ServiceAccount and least-privilege RBAC. Do not grant cluster-admin just to read pod status or restart a workload. Separate read permissions from mutation permissions and scope permissions to the target namespace where practical.

## 4. Recovery safeguards required before execution

Before setting `DRY_RUN = False` or implementing a real action, add:

1. Human approval or a documented policy for each action class.
2. Restart baseline/delta or timestamp-aware incident correlation.
3. Per-service cooldown and maximum restart count per time window.
4. Circuit breaker and escalation after repeated failures.
5. Dependency-aware exclusions.
6. Pre-action snapshot and explicit target validation.
7. Post-action readiness and application-level verification.
8. Audit log with actor, reason, evidence, action, timestamp and result.
9. Timeout and failure handling for the recovery action.
10. Rollback or escalation when recovery does not restore service.
11. RBAC and secret handling.
12. Automated tests for policy and action behavior.

## 5. Known limitations

- Fixed string matching is brittle and can miss new log formats.
- A random failure mode is not deterministic for repeatable testing.
- `restart_count > 0` can refer to an older restart, not necessarily the current incident.
- Aggregating multiple pod states requires more robust label-based and per-container logic.
- `/health` is a shallow process endpoint, not an end-to-end dependency check.
- Reports are overwritten snapshots, not durable audit history.
- The project does not currently include metrics, tracing, alerting, dashboards, CI/CD or production deployment.
- No claim of production readiness is made.
