# Intelligent Kubernetes Self-Healing & Log-Based RCA

> A portfolio project demonstrating log-based incident classification, Kubernetes workload inspection, safety-aware recovery decisions, and auditable recovery planning.

**Repository:** [project-2-intelligent-self-healing](https://github.com/avinashsrocks1-dot/project-2-intelligent-self-healing)  
**Status:** Phase 1 — RCA and recovery planning implemented; custom recovery execution is not yet implemented.  
**Environment:** Ubuntu 24.04.5 on WSL2, Docker Engine, kind, Kubernetes, Python and Flask.

---

## 1. Project overview

This project simulates four application services running in Kubernetes and demonstrates how an operations automation workflow can:

1. collect current and previous container logs;
2. identify known error signatures;
3. classify incidents by category and severity;
4. inspect Kubernetes pod state and restart information;
5. choose a conservative recovery recommendation;
6. save machine-readable RCA and recovery-plan reports.

The design deliberately separates **diagnosis** from **recovery decisions**. A dependency timeout should not trigger a blind pod restart, and a container process that Kubernetes has already restarted should not automatically receive a second restart from the custom engine.

### Current implementation boundary

The current recovery engine runs with `DRY_RUN = True`. It produces decisions and JSON plans; it does **not** execute `kubectl delete pod`, restart a Deployment, patch resources, or otherwise modify Kubernetes resources.

The invoice process-crash test demonstrated Kubernetes' built-in container restart behavior. The custom recovery engine subsequently detected the restart and reported `KUBERNETES_RECOVERED`. These are separate mechanisms and must not be described as a custom-engine restart.

## 2. Problem statement

In a distributed application environment, an unhealthy service can have different causes:

- application-level errors;
- a terminated process;
- a request that hangs;
- an unavailable external dependency;
- intermittent failures;
- unknown or insufficient log evidence.

A restart may help some process-level failures, but it is not a universal remedy. Restarting a service during a dependency outage can create additional load and hide the real cause. This project explores a safer workflow: **observe → classify → validate → decide → report**.

## 3. Architecture at a glance

```mermaid
flowchart TD
    A["Four sample Flask services"] --> B["Kubernetes namespace: project2"]
    B --> C["Container logs: current + previous"]
    C --> D["RCA engine"]
    B --> E["Kubernetes pod status"]
    D --> F["Recovery decision engine"]
    E --> F
    F --> G["Safety policy"]
    G --> H["Dry-run recovery plan"]
    D --> I["latest_rca_report.json"]
    H --> J["latest_recovery_plan.json"]
```

See [Architecture and design](docs/architecture.md) and the [Canva-style diagrams](docs/diagrams/).

## 4. Simulated services

| Service | Failure mode | Expected evidence | Intended decision |
|---|---|---|---|
| `invoice-service` | `process-crash` | `PROCESS_CRASH` in previous container logs | Check Kubernetes restart and readiness; avoid duplicate recovery |
| `order-service` | `hang` | `SIMULATED_HANG` | Validate responsiveness before considering recovery |
| `shipping-service` | `timeout` | `DEPENDENCY_TIMEOUT` | Investigate dependency; do not blindly restart |
| `payment-service` | `intermittent` | `INTERMITTENT_ERROR` when the random failure branch occurs | Monitor and gather more evidence |

The `intermittent` scenario is probabilistic. A single request may succeed without producing an error signature.

## 5. Technology stack

- **OS:** Ubuntu 24.04.5 LTS under WSL2
- **Container runtime:** Docker Engine 29.1.3
- **Local Kubernetes:** kind 0.30.0; Kubernetes node v1.34.0
- **CLI:** kubectl 1.34.13
- **Language:** Python 3.12.3
- **Application:** Flask 3.1.1
- **Image tags:** `project2-self-healing:v1`, `project2-self-healing:v2`
- **Version control:** Git; GitHub

Versions are the versions verified during the build session, not a promise that newer versions will behave identically.

## 6. Repository structure

```text
project-2-intelligent-self-healing/
├── app/
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── config/                  # reserved for future policy/config files
├── docs/
│   ├── architecture.md
│   ├── command-reference.md
│   ├── design-decisions.md
│   ├── improvement-roadmap.md
│   ├── operations-runbook.md
│   ├── testing-and-validation.md
│   ├── security-and-limitations.md
│   └── diagrams/
├── k8s/
│   └── deployments.yaml
├── logs/                    # reserved for optional local test captures
├── reports/
│   ├── latest_rca_report.json
│   └── latest_recovery_plan.json
├── scripts/
│   ├── rca_engine.py
│   └── recovery_engine.py
├── .gitignore
└── README.md
```

Some directories (`config/`, `docs/`, `logs/`) may not yet exist in the live repository. The documentation bundle adds the `docs/` structure; empty reserved directories are not required to be committed.

## 7. Prerequisites

Install or verify:

- Docker Engine
- kind
- kubectl
- Python 3.12 and the matching `venv` package
- Git
- GitHub CLI (`gh`) only if using the documented browser-based authentication flow

Verify the tools:

```bash
docker --version
kubectl version --client
kind version
python3 --version
git --version
```

The local kind cluster used in this project was named `devops-project`, with context `kind-devops-project`. Project 2 uses a dedicated namespace called `project2` to isolate it from Project 1.

## 8. Local setup and deployment

Run from the repository root.

### 8.1 Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
python --version
pip --version
```

If venv creation reports that `ensurepip`/`venv` is unavailable on Ubuntu, install the matching package first. For Python 3.12, the package used in the setup troubleshooting was:

```bash
sudo apt update
sudo apt install -y python3.12-venv
```

Then retry virtual-environment creation. Do not use the system-wide pip to install this project's dependencies.

### 8.2 Install Python dependencies

```bash
pip install -r app/requirements.txt
```

### 8.3 Build the application image

The build session produced two tags:

```bash
docker build -t project2-self-healing:v1 ./app
docker build -t project2-self-healing:v2 ./app
```

The second build was the image used for the invoice `process-crash` test. For a fresh rebuild, use the intended tag and then load that tag into kind.

### 8.4 Load the image into kind

```bash
kind load docker-image project2-self-healing:v1 --name devops-project
kind load docker-image project2-self-healing:v2 --name devops-project
```

Only load the tag that the manifest references. `imagePullPolicy: IfNotPresent` allows Kubernetes to use the image already loaded into the kind node.

### 8.5 Create the namespace and deploy

```bash
kubectl create namespace project2
kubectl apply -f k8s/deployments.yaml
kubectl get deployments,pods -n project2
```

If the namespace already exists, `kubectl create namespace` may report that it already exists; that is not a reason to delete or recreate it.

### 8.6 Validate service health

```bash
kubectl get deployments,pods -n project2
kubectl get pods -n project2 -o wide
kubectl describe deployment invoice-service -n project2
```

The Flask application exposes `/` and `/health` on container port `5000`. The Kubernetes readiness and liveness probes use `/health`.

## 9. Run the analysis workflow

Activate the virtual environment and run from the repository root:

```bash
python -m py_compile app/app.py
python -m py_compile scripts/rca_engine.py
python -m py_compile scripts/recovery_engine.py

python scripts/rca_engine.py
python scripts/recovery_engine.py
```

Expected report files:

- `reports/latest_rca_report.json`
- `reports/latest_recovery_plan.json`

The exact report content changes as service logs and pod state change.

## 10. Failure simulation

The app exposes `/work` to trigger the configured failure mode. Example commands used during testing:

```bash
# Invoice process termination test
kubectl exec deployment/invoice-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work")'

# Shipping dependency-timeout test
kubectl exec deployment/shipping-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work")'

# Order hang test (the app sleeps for about 30 seconds)
kubectl exec deployment/order-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work", timeout=35)'
```

The invoice process-termination test may cause the `kubectl exec` client to report a non-zero exit such as `137` because the container process terminates while the exec session is active. Confirm the actual container termination using Kubernetes status and previous logs:

```bash
kubectl get pods -n project2
kubectl describe pod <invoice-pod-name> -n project2
kubectl logs deployment/invoice-service -n project2 --previous
```

The shipping timeout returns HTTP 504. The order hang delays the request for approximately 30 seconds; the `/health` endpoint can still respond because the test route sleeps within its request handler. The payment intermittent failure is random and may need repeated requests to observe an error.

## 11. Expected RCA and recovery behavior

| Evidence | RCA classification | Recovery-plan behavior |
|---|---|---|
| `PROCESS_CRASH` | CRITICAL / container process termination | Inspect restart count, last termination and previous logs; recognize Kubernetes recovery if pod is Running and Ready |
| `SIMULATED_CRASH` | HIGH / application failure | Manual review; no automatic restart |
| `SIMULATED_HANG` | HIGH / application hang | Validate responsiveness |
| `DEPENDENCY_TIMEOUT` | MEDIUM / dependency failure | Do not restart; investigate dependency |
| `INTERMITTENT_ERROR` | MEDIUM / intermittent application failure | Monitor and gather more evidence |
| No configured signature | `NO_KNOWN_ERROR` | Does not mean healthy; report absence of known signature |

`LOG_RETRIEVAL_FAILED` is distinct from `NO_KNOWN_ERROR`: the former means the engine could not obtain usable log evidence; the latter means logs were obtained but no configured signature matched.

## 12. Safety model

The recovery engine is intentionally conservative:

- It runs in dry-run mode.
- Dependency timeouts do not cause blind restarts.
- A detected process crash is checked against Kubernetes state.
- Unknown/no-signature results are not treated as proof of health.
- The current implementation writes a plan rather than changing cluster resources.

Before enabling any real recovery action, add authorization, rate limits, restart baselines, cooldowns, audit logs, rollback/verification logic, and tests for failure of the recovery action itself.

## 13. Test evidence

The build session verified:

- Four Deployments were accepted by `kubectl apply --dry-run=client`.
- Invoice process crash emitted `PROCESS_CRASH` in previous logs; Kubernetes restart count increased and the pod returned to Running/Ready.
- Shipping service emitted `DEPENDENCY_TIMEOUT` and returned HTTP 504; recovery plan selected `DO_NOT_RESTART`.
- Order service emitted `SIMULATED_HANG`; recovery plan selected `VALIDATE_RESPONSIVENESS`.
- Payment service sometimes produced no known signature because the failure mode is probabilistic.
- Both Python engines passed `py_compile`.
- Project 2 was committed and pushed to GitHub; working tree was clean after push.

These are local lab tests, not production validation or a claim of production-grade reliability.

## 14. Known limitations

1. Error classification is based on fixed log signatures, not semantic analysis or a trained model.
2. Intermittent failure simulation is random.
3. Recovery is dry-run only.
4. Restart-count handling can mistake a historical restart for a new recovery; baseline/delta tracking is required.
5. Pod selection/status aggregation needs stronger handling for multiple replicas and labels.
6. No persistent event store, metrics backend, distributed tracing, or dashboard is included.
7. No authentication/authorization layer or secrets integration is included.
8. No automated unit/integration test suite is included yet.
9. The local Docker image is loaded into kind; a public registry publishing workflow is not yet documented as implemented.
10. The sample JSON reports are snapshots and can become stale after new tests.

## 15. Improvement roadmap

See [Improvement roadmap](docs/improvement-roadmap.md). Recommended order:

- **P1:** robust Kubernetes status model, restart baseline, tests and structured logging;
- **P2:** policy configuration, event history, recovery audit and approval controls;
- **P3:** controlled recovery executor with cooldowns, rate limits and post-action health checks;
- **P4:** Prometheus/Grafana, alert integration, CI pipeline, registry and multi-replica testing.

## 16. Documentation index

- [Architecture and design](docs/architecture.md)
- [Command reference — command and purpose](docs/command-reference.md)
- [Design decisions](docs/design-decisions.md)
- [Testing and validation](docs/testing-and-validation.md)
- [Operations runbook](docs/operations-runbook.md)
- [Security and limitations](docs/security-and-limitations.md)
- [Improvement roadmap](docs/improvement-roadmap.md)
- [Architecture diagrams](docs/diagrams/)

## 17. Disclaimer

This is an educational portfolio project built with simulated workloads in a local Kubernetes cluster. Do not deploy its current recovery logic into production. Review permissions, policies, observability, failure modes, and operational safeguards before adapting the design to a real environment.
