# Operations Runbook

## 1. Safety checks before running commands

```bash
cd ~/DevOps-Projects/project-2-intelligent-self-healing
kubectl config current-context
kubectl get nodes
kubectl get deployments,pods -n project2
```

Confirm the context is `kind-devops-project`. Keep Project 2 commands scoped to namespace `project2`. Do not apply Project 2 manifests to the default namespace.

## 2. Run RCA and recovery planning

```bash
source venv/bin/activate
python scripts/rca_engine.py
python scripts/recovery_engine.py
```

Review the JSON outputs:

```bash
cat reports/latest_rca_report.json
cat reports/latest_recovery_plan.json
```

The recovery engine is dry-run only in this phase.

## 3. Inspect logs

```bash
kubectl logs deployment/invoice-service -n project2 --tail=100
kubectl logs deployment/invoice-service -n project2 --previous --tail=100
kubectl logs deployment/order-service -n project2 --tail=100
kubectl logs deployment/shipping-service -n project2 --tail=100
kubectl logs deployment/payment-service -n project2 --tail=100
```

The `--previous` option is useful only when a previous container instance exists.

## 4. Inspect pod restart and readiness

```bash
kubectl get pods -n project2
kubectl get pods -n project2 -o json
kubectl describe pod <pod-name> -n project2
```

Check:
- pod phase;
- Ready condition;
- container state;
- restart count;
- last termination reason and exit code;
- recent Kubernetes events.

Do not interpret a historical restart count as proof that the current incident was recovered.

## 5. Roll out manifest changes

Before applying changes:

```bash
kubectl apply --dry-run=client -f k8s/deployments.yaml
```

Only after reviewing the diff and confirming the target context/namespace should a maintainer run:

```bash
kubectl apply -f k8s/deployments.yaml
kubectl rollout status deployment/invoice-service -n project2
kubectl rollout status deployment/order-service -n project2
kubectl rollout status deployment/shipping-service -n project2
kubectl rollout status deployment/payment-service -n project2
```

These rollout commands are operational examples. The client-side dry-run itself does not modify resources.

## 6. Troubleshooting guide

| Symptom | Checks |
|---|---|
| Pod ImagePullBackOff | Confirm image tag in manifest; confirm image loaded into the correct kind cluster; inspect pod events. |
| Pod CrashLoopBackOff | `kubectl logs --previous`; `kubectl describe pod`; inspect exit code and restart count. |
| RCA says LOG_RETRIEVAL_FAILED | Check current context, namespace, deployment/pod existence, permissions and kubectl errors. |
| RCA says NO_KNOWN_ERROR | Confirm logs were retrieved; compare actual log strings with configured `ERROR_RULES`; remember this is not a health assertion. |
| Recovery says KUBERNETES_RECOVERED | Verify the pod is Running and Ready; check restart count and last termination details. |
| Dependency timeout | Investigate upstream dependency, DNS, network, endpoint and service configuration; do not blindly restart the caller. |
| Order request takes ~30 seconds | Expected for `FAILURE_MODE=hang`; inspect request behavior and application logs. |
| Payment has no error on one run | Expected because the failure is probabilistic; repeat a controlled number of requests and correlate results. |

## 7. Project 1 protection

Project 1 runs in the default namespace. Do not use broad commands such as `kubectl delete all --all` without an explicit namespace and review. Do not delete the kind cluster to reset Project 2. If Project 2 needs cleanup, first inspect the exact resources in `project2` and remove only those resources after confirmation.
