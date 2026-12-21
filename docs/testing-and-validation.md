# Testing and Validation

## 1. Test scope

The tests were executed in a local kind cluster, not in a production environment. They validate simulated application behavior, log signature detection, Kubernetes restart behavior and conservative decision planning.

## 2. Environment

| Item | Verified value |
|---|---|
| OS | Ubuntu 24.04.5 LTS under WSL2 |
| Docker | 29.1.3 |
| kind | 0.30.0 |
| kubectl | 1.34.13 |
| Python | 3.12.3 |
| Cluster | `devops-project` |
| Context | `kind-devops-project` |
| Project 2 namespace | `project2` |

## 3. Syntax and manifest validation

Commands:

```bash
python -m py_compile app/app.py
python -m py_compile scripts/rca_engine.py
python -m py_compile scripts/recovery_engine.py
kubectl apply --dry-run=client -f k8s/deployments.yaml
```

Observed result:
- Python compilation completed without syntax errors.
- Client-side dry-run returned `configured (dry run)` for invoice, order, shipping and payment Deployments.

## 4. Scenario results

### 4.1 Invoice — process termination

Test:
- Live invoice Deployment was updated to image `project2-self-healing:v2` and `FAILURE_MODE=process-crash`.
- `/work` terminated the Flask process.
- The exec client reported exit code 137, which is not the same thing as the process's recorded termination exit code.
- Previous container logs showed `PROCESS_CRASH`.
- Kubernetes pod status showed restart count 1 and last termination exit code 1.
- The pod returned to Running/Ready.
- RCA classified the incident as CRITICAL.
- Recovery planner reported `KUBERNETES_RECOVERED`.

Interpretation:
Kubernetes performed the restart. The custom engine inspected and recognized the platform recovery; it did not execute a restart.

### 4.2 Shipping — dependency timeout

Test:
- `/work` returned HTTP 504.
- Logs contained `DEPENDENCY_TIMEOUT`.
- `/health` continued to return 200.
- RCA classified the dependency issue as MEDIUM.
- Recovery planner returned `DO_NOT_RESTART`.

Interpretation:
A dependency issue should be investigated at the dependency boundary rather than blindly restarting the application container.

### 4.3 Order — simulated hang

Test:
- `/work` delayed for approximately 30 seconds.
- Logs contained `SIMULATED_HANG` and then `REQUEST_SUCCESS`.
- RCA classified the issue as HIGH.
- Recovery planner returned `VALIDATE_RESPONSIVENESS`.

Interpretation:
A slow request is not automatically evidence that a pod should be restarted. Measure latency and responsiveness first.

### 4.4 Payment — intermittent failure

Test:
- The failure branch is random (50% probability per `/work` request).
- A run may not produce an error signature.
- In the captured latest analysis, the service returned `NO_KNOWN_ERROR`.

Interpretation:
`NO_KNOWN_ERROR` means no configured signature was found in retrieved logs. It does not prove that the service is healthy. Repeat the test and correlate multiple requests for a more reliable result.

## 5. Reports

The scripts write:

- `reports/latest_rca_report.json`
- `reports/latest_recovery_plan.json`

Treat these as snapshots. Regenerate them after changing service behavior or running a new test. Consider timestamped reports or an append-only event store in a future phase.

## 6. Current test gaps

- No automated pytest suite.
- No deterministic test injection for the intermittent branch.
- No multi-replica status test.
- No test where log retrieval itself fails.
- No test for stale restart count vs. a new crash.
- No test for recovery action failure (because execution is not implemented).
- No load, resilience, security or chaos testing.
