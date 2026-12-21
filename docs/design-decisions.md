# Design Decisions and Rationale

## 1. Separate namespace for Project 2

**Decision:** deploy the four simulated services into `project2`, not the default namespace.

**Reason:** Project 1 already runs in the same kind cluster. Namespace scoping makes it easier to inspect and manage Project 2 without accidentally changing Project 1. A namespace is an organizational/isolation boundary, not a substitute for RBAC or network policy.

## 2. Reuse the existing kind cluster

**Decision:** use the existing `devops-project` kind cluster and its `kind-devops-project` context.

**Reason:** avoid unnecessary cluster duplication and demonstrate multi-project namespace separation. All Project 2 commands are explicitly namespaced.

## 3. Four services with different failure modes

**Decision:** simulate process termination, application hang, dependency timeout and intermittent errors.

**Reason:** demonstrate that failures have different causes and should not all lead to the same action. This gives the RCA and policy engine multiple decision paths.

## 4. Flask `/health` separate from `/work`

**Decision:** `/health` returns a simple 200 response; `/work` exercises the configured failure mode.

**Reason:** demonstrate that Kubernetes process/pod health and business-operation health are different signals. A service may pass its health probe while a particular operation fails or times out. In a real system, health endpoints need carefully designed semantics and should not accidentally hide critical dependency failures.

## 5. Current and previous container logs

**Decision:** retrieve recent logs and `--previous` logs.

**Reason:** after a process exits and Kubernetes restarts the container, the current container log stream may not contain the final message from the terminated instance. Previous logs preserve useful crash evidence. A failure to retrieve logs must not be reported as “no error found.”

## 6. Signature-based RCA first

**Decision:** use explicit signatures such as `PROCESS_CRASH`, `DEPENDENCY_TIMEOUT` and `SIMULATED_HANG`.

**Reason:** signatures are deterministic, explainable and easy to test in a small portfolio lab. They are a baseline, not a substitute for richer parsing, metrics, tracing or anomaly detection.

## 7. Separate RCA from recovery planning

**Decision:** `rca_engine.py` classifies the issue; `recovery_engine.py` combines the finding with Kubernetes status and applies a policy.

**Reason:** diagnosis and action are different concerns. This separation makes policies easier to review and test, and avoids coupling log parsing directly to cluster mutation.

## 8. Dry-run recovery

**Decision:** `DRY_RUN = True`; decisions are written to JSON without executing restarts.

**Reason:** safe development and demonstration. It allows validation of classification and policy logic without causing repeated restarts or hiding an underlying dependency issue. Real execution is a future phase requiring guardrails.

## 9. Do not restart on dependency timeout

**Decision:** `DEPENDENCY_TIMEOUT` maps to `DO_NOT_RESTART`.

**Reason:** the application process can be healthy while an upstream service is unavailable. Restarting the caller often does not repair the dependency and may amplify load.

## 10. Check Kubernetes recovery before taking further action

**Decision:** for `PROCESS_CRASH`, inspect restart count, pod phase and readiness.

**Reason:** Kubernetes Deployments normally restart failed containers according to pod restart policy. A custom controller should avoid duplicate recovery when the platform already restored the container.

**Known gap:** a cumulative restart count is not proof that the current incident caused a new restart. Implement a baseline or compare container termination timestamps/restart deltas before relying on this logic for real actions.

## 11. JSON reports

**Decision:** write `latest_rca_report.json` and `latest_recovery_plan.json`.

**Reason:** machine-readable evidence is easy to inspect, diff, archive and consume from a future dashboard or CI pipeline. The current `latest_` files are snapshots, not a durable event history.

## 12. Local image loading into kind

**Decision:** build Docker images locally and load them into kind.

**Reason:** simple reproducible local lab workflow without requiring a public image registry. A future CI/CD stage can publish versioned images to a registry.

## 13. Declarative Kubernetes manifests

**Decision:** keep service definitions in `k8s/deployments.yaml`.

**Reason:** desired state is reviewable and repeatable. The manifest should be the source of truth; avoid unrecorded imperative changes that cause live state and repository configuration to drift.
