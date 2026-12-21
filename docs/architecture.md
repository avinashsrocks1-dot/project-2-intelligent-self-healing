# Architecture and Technical Design

## 1. Architectural objective

Build a safe, explainable pipeline that turns application log evidence and Kubernetes runtime state into a recovery recommendation. The key principle is to separate **what the logs say**, **what Kubernetes reports**, and **what action policy allows**.

## 2. Logical architecture

```mermaid
flowchart TB
    subgraph Workloads["Workload layer — namespace project2"]
      INV["invoice-service"]
      ORD["order-service"]
      SHP["shipping-service"]
      PAY["payment-service"]
    end
    subgraph Platform["Kubernetes platform"]
      POD["Pods / container status"]
      PROBE["Readiness + liveness probes"]
      RESTART["Kubernetes container restart policy"]
    end
    subgraph Intelligence["Analysis and decision layer"]
      COLLECT["Log collector: current + previous"]
      RCA["RCA signature classifier"]
      STATE["Kubernetes status inspector"]
      POLICY["Recovery policy / decision engine"]
    end
    subgraph Evidence["Outputs"]
      RCAJSON["latest_rca_report.json"]
      PLANJSON["latest_recovery_plan.json"]
    end
    Workloads --> COLLECT
    Workloads --> POD
    POD --> PROBE
    POD --> RESTART
    COLLECT --> RCA
    POD --> STATE
    RCA --> POLICY
    STATE --> POLICY
    POLICY --> PLANJSON
    RCA --> RCAJSON
```

## 3. Component responsibilities

| Component | Responsibility | Current implementation |
|---|---|---|
| Flask sample app | Emit deterministic or probabilistic failure signatures | `app/app.py` |
| Docker image | Package the app and pinned Flask dependency | `app/Dockerfile`, `app/requirements.txt` |
| Kubernetes Deployments | Run four isolated service instances in `project2` | `k8s/deployments.yaml` |
| Log retrieval | Fetch recent logs and previous container logs | `get_logs()` in `scripts/rca_engine.py` |
| RCA classifier | Match known signatures and attach category/severity/action guidance | `ERROR_RULES`, `analyze_logs()` |
| Kubernetes inspector | Read pod phase, readiness, restart count and last termination | `get_kubernetes_status()` in `scripts/recovery_engine.py` |
| Recovery planner | Convert findings and runtime state into a safe decision | `scripts/recovery_engine.py` |
| Reports | Preserve machine-readable analysis and decision output | `reports/*.json` |

## 4. End-to-end flow

1. A simulated request reaches one of the Flask services.
2. The configured failure mode emits a recognizable log line or response.
3. Kubernetes may independently restart a container if its process exits. A normal HTTP 500 or dependency timeout does not, by itself, mean the container process has exited.
4. The RCA engine retrieves recent logs (`--since=30m --tail=200`) and previous container logs (`--previous --tail=200`).
5. The classifier searches the combined evidence for known signatures.
6. The recovery engine inspects pod status, readiness and restart information.
7. A policy maps the issue and runtime state to a decision.
8. The engine writes a JSON recovery plan. In this phase, it does not execute the plan.

## 5. Failure taxonomy

| Signature | Meaning | Severity | Why the decision is conservative |
|---|---|---|---|
| `PROCESS_CRASH` | Main process deliberately terminates | CRITICAL | Kubernetes may already have restarted it; avoid duplicate action |
| `SIMULATED_CRASH` | App returns an application error | HIGH | HTTP error does not prove container needs restart |
| `SIMULATED_HANG` | Request handler is delayed | HIGH | Validate latency and responsiveness first |
| `DEPENDENCY_TIMEOUT` | External dependency unavailable | MEDIUM | Restarting this service may not fix the dependency |
| `INTERMITTENT_ERROR` | Some requests fail randomly | MEDIUM | Collect a larger sample and monitor trend |

## 6. Kubernetes health semantics

- **Liveness probe:** asks whether Kubernetes should restart a container because it is not functioning.
- **Readiness probe:** asks whether the pod should receive service traffic.
- **Restart count:** cumulative container restart count for the pod/container lifetime; it is not inherently a timestamped indication that a new incident just recovered.
- **Previous logs:** useful after a container restart because the current container may no longer contain the terminated process's final output.

The current manifest probes `/health`. The test app's `/health` endpoint is intentionally simple and returns 200. It is not a deep dependency check. Consequently, the service can be Ready while `/work` returns 504 or experiences a 30-second delay. This is intentional for demonstrating the difference between process health and business-operation health.

## 7. Namespace isolation

Project 2 runs in namespace `project2` within the existing kind cluster. Project 1 remains in the default namespace. Namespace separation reduces accidental cross-project changes and allows scoped commands such as:

```bash
kubectl get pods -n project2
kubectl logs deployment/invoice-service -n project2
```

It is not a complete security boundary by itself; RBAC and network policies would be needed for stronger isolation.

## 8. Current vs target architecture

**Current phase:** log retrieval → signature matching → pod-state inspection → dry-run decision → JSON reports.

**Target phase:** add durable event history, configurable policies, restart baselines, human approval for high-risk actions, controlled execution, post-action health validation, audit records and observability dashboards.

See [future-state diagram](diagrams/future-state-architecture.mmd).
