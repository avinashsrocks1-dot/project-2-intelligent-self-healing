# Intelligent Kubernetes Self-Healing System

> A hands-on DevOps/SRE project that detects application problems from Kubernetes container logs, explains what went wrong, and recommends a safe next step.

## 1. What does this project do?

Imagine you are looking after four applications running in Kubernetes:

- Invoice Service
- Order Service
- Shipping Service
- Payment Service

Sometimes an application crashes, becomes slow, or cannot reach another service. Normally, an engineer has to inspect logs, understand the problem, and decide what to do.

**This project helps with that process.**

It collects application logs, looks for known error messages, identifies the type of problem, and prepares a recovery recommendation. The current recovery engine runs in **DRY-RUN mode**, so it does not make changes to Kubernetes.

## 2. How does it work?

```mermaid
flowchart TD
    A["☸️ Kubernetes applications<br/>Invoice · Order · Shipping · Payment"]
    B["📄 Collect application logs"]
    C["🔎 RCA engine<br/>Find known error patterns"]
    D["🧠 Recovery decision engine<br/>Choose a safe recommendation"]
    E["🛡️ DRY-RUN recovery plan<br/>No Kubernetes changes"]
    F["📊 JSON reports<br/>RCA results + recovery decisions"]
    G["📈 Dashboard<br/>Planned next enhancement"]

    A --> B --> C --> D --> E --> F
    F -. "Future enhancement" .-> G

    classDef workload fill:#173B62,color:#fff,stroke:#173B62,stroke-width:2px
    classDef collect fill:#245B78,color:#fff,stroke:#245B78,stroke-width:2px
    classDef analyze fill:#286653,color:#fff,stroke:#286653,stroke-width:2px
    classDef decide fill:#79552B,color:#fff,stroke:#79552B,stroke-width:2px
    classDef safe fill:#525B70,color:#fff,stroke:#525B70,stroke-width:2px
    classDef future fill:#6B4E78,color:#fff,stroke:#6B4E78,stroke-width:2px

    class A workload
    class B collect
    class C analyze
    class D decide
    class E,F safe
    class G future
```

**In one sentence:** Kubernetes runs the sample applications → the project reads their logs → identifies known problems → recommends what should happen → saves the results for review.

A larger editable version of this diagram is available at [`docs/diagrams/project-overview.mmd`](docs/diagrams/project-overview.mmd).

## 3. What problems does it recognize?

| Sample service | Simulated problem | What the project does |
|---|---|---|
| Invoice | Application process exits | Checks Kubernetes restart and readiness information |
| Order | Request takes too long | Recommends checking responsiveness |
| Shipping | Dependency timeout | Recommends not blindly restarting the application |
| Payment | Intermittent error | Monitors; a known error may not appear in every test |

These are **simulated learning scenarios**, not real company production incidents.

## 4. What has been built?

| Component | Status | Simple explanation |
|---|---|---|
| Four sample applications | Done | Test services running in Kubernetes |
| Failure simulation | Done | Can reproduce example application problems |
| Log collection | Done | Reads current and previous container logs |
| RCA engine | Done | Matches logs against known error patterns |
| Recovery decision engine | Done | Creates a safe recommendation |
| JSON reports | Done | Saves RCA and recovery results |
| Kubernetes custom restart automation | Not yet | Current recovery engine does not execute restarts |
| Web dashboard | Planned | A visual screen to show service health and decisions |

### Important: What does “self-healing” mean in this version?

Kubernetes already has its own restart behaviour. In our process-crash test, Kubernetes restarted the failed container.

Our Python recovery engine **observes that result and records a decision**. It is currently in DRY-RUN mode and does not restart pods itself. This is intentional: recovery should be validated and protected by safeguards before automation is enabled.

## 5. Technologies used

- **Kubernetes / kind** – runs the sample services on a local cluster.
- **Docker** – packages the Python applications into container images.
- **Python** – implements log analysis and recovery decisions.
- **Flask** – provides simple sample application endpoints.
- **kubectl** – reads Kubernetes logs and pod status.
- **JSON** – stores analysis and recovery reports.

## 6. Project layout

```text
project-2-intelligent-self-healing/
├── app/                 # Sample Flask application
├── k8s/                 # Kubernetes deployment files
├── scripts/
│   ├── rca_engine.py    # Reads logs and identifies problems
│   └── recovery_engine.py # Recommends a safe next step
├── reports/             # Generated JSON reports
├── docs/                # Detailed explanations and guides
│   └── diagrams/        # Editable architecture diagrams
└── README.md            # This overview
```

## 7. Run the project

Run these commands from the project folder in your Ubuntu/WSL terminal.

### Check the Kubernetes context and sample services

```bash
kubectl config current-context
kubectl get deployments,pods -n project2
```

### Run log-based root cause analysis

```bash
python scripts/rca_engine.py
```

This creates or updates:

```text
reports/latest_rca_report.json
```

### Generate the recovery recommendation

```bash
python scripts/recovery_engine.py
```

This creates or updates:

```text
reports/latest_recovery_plan.json
```

The recovery engine is currently in **DRY-RUN mode**. It prints that no Kubernetes resources were modified.

## 8. Why did I build this?

This project is a practical way to learn and demonstrate SRE/DevOps activities:

- Investigating application logs.
- Identifying common failure patterns.
- Checking Kubernetes pod health and restart information.
- Choosing recovery actions carefully instead of restarting everything.
- Keeping reports that explain what was detected and recommended.

## 9. Next improvements

1. Build a simple dashboard showing services, detected issues, and recovery recommendations.
2. Improve detection using timestamps and stronger log-pattern matching.
3. Add per-pod health checks and better handling of multiple replicas.
4. Add approval controls, audit history, and recovery safeguards.
5. Only after thorough testing, consider controlled automated recovery.

## 10. Important project note

This is a **local portfolio and learning project** using simulated services and failure scenarios. It is not connected to a company's production environment. The current Python recovery engine only creates recommendations; it does not perform custom pod restarts.

---

**Project:** Intelligent Kubernetes Self-Healing System  
**Focus:** Kubernetes · Python · Docker · Log-based RCA · SRE  
**Purpose:** Demonstrate how application problems can be investigated and safe recovery decisions can be prepared.
