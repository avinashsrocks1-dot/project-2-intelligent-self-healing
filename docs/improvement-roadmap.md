# Improvement Areas and Roadmap

## Priority 1 — Correctness and testability

| Improvement | Why it matters | Acceptance criteria |
|---|---|---|
| Restart baseline/delta | Avoid interpreting historical restarts as recovery for the current incident. | A prior restart does not satisfy a new incident; a new restart is correlated by timestamp/UID/container state. |
| Per-pod/per-container status model | Current aggregation is simplistic for replicas and multiple containers. | Select pods by labels; evaluate every matching pod and relevant container. |
| Deterministic scenario controls | Random failures make tests inconsistent. | Add a test-only deterministic seed or explicit failure counter/endpoint. |
| Unit tests | Protect parsing and policy logic from regressions. | pytest tests for every signature, missing logs, unknown signatures and Kubernetes states. |
| Structured output and timestamps | Make reports easier to compare and audit. | Each finding has UTC timestamp, namespace, pod/container identity and evidence source. |

## Priority 2 — Stronger diagnosis

- Parse structured JSON logs when available.
- Include request IDs, pod UID, container name and image digest.
- Correlate logs with Kubernetes events and container termination reason.
- Add metrics such as request rate, error rate, latency percentiles and saturation.
- Distinguish application exceptions, process exit, OOMKilled, probe failure, node pressure and dependency outage.
- Support multiple signatures and confidence/evidence scores rather than stopping at the first matching rule.
- Add explicit `INSUFFICIENT_EVIDENCE` and `LOG_RETRIEVAL_FAILED` states.

## Priority 3 — Safe recovery execution

Do not implement restart execution until Priority 1 safeguards are in place.

- Introduce a policy file (YAML) for per-error action, severity, cooldown and approval.
- Add a human-approval workflow for high-risk actions.
- Use least-privilege Kubernetes RBAC.
- Record a restart baseline and incident ID.
- Apply per-service cooldowns and maximum recovery attempts.
- Validate the exact target Deployment/pod before mutation.
- Perform controlled action (e.g., rollout restart) only for approved failure categories.
- Wait for rollout and verify both Kubernetes readiness and application-level behavior.
- Escalate rather than loop if recovery fails.

## Priority 4 — Observability and platform integration

- Prometheus metrics and Grafana dashboards.
- OpenTelemetry traces and correlated logs.
- Alert routing (for example PagerDuty/Teams) as an integration layer, not as the sole source of diagnosis.
- Durable incident store (SQLite for lab, PostgreSQL for a larger implementation).
- Recovery audit dashboard and service-level summaries.

## Priority 5 — Delivery engineering

- GitHub Actions: lint, unit tests, image build and vulnerability scan.
- Publish immutable image tags to a container registry.
- Add Helm or Kustomize for environment overlays.
- Add multi-replica, resource pressure and node-failure tests.
- Add documentation screenshots/architecture export.
- Add a demo script that reproduces each scenario from a clean cluster.

## Suggested phased delivery

```mermaid
flowchart LR
  A["Phase 1<br/>RCA + dry-run<br/>COMPLETED"] --> B["Phase 2<br/>Correctness + tests"]
  B --> C["Phase 3<br/>Policy + approval"]
  C --> D["Phase 4<br/>Controlled recovery"]
  D --> E["Phase 5<br/>Observability + CI/CD"]
```

## Definition of done for the next phase

- Restart baseline logic tested against old and new restart events.
- Unit tests cover every error signature and decision path.
- Multiple pod replicas are handled correctly.
- Recovery decisions are deterministic for a given input.
- No action is executed without an explicit policy approval.
