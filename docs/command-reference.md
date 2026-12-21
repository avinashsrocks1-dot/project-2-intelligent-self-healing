# Command Reference — What Was Run and Why

This reference distinguishes commands confirmed in the build session from general repeatable workflow commands. Commands below are grouped by purpose. Run Kubernetes commands from the project root and keep the `-n project2` namespace flag on Project 2 operations.

## 1. Environment verification

| Command | Purpose / why |
|---|---|
| `pwd` | Confirm current working directory before file or Git operations. |
| `docker --version` | Verify Docker CLI/runtime version. |
| `kubectl version --client` | Verify kubectl client installation. |
| `kind version` | Verify kind installation. |
| `python --version` | Verify active virtual-environment Python. |
| `pip --version` | Verify pip belongs to the active virtual environment. |
| `which python` | Confirm Python resolves to project `venv`. |
| `which pip` | Confirm pip resolves to project `venv`. |
| `kubectl config current-context` | Confirm commands target the intended kind context. |
| `kubectl get nodes` | Confirm local Kubernetes node is Ready. |

Verified environment during this build: Docker 29.1.3, kubectl 1.34.13, kind 0.30.0, Python 3.12.3, cluster `devops-project`, context `kind-devops-project`.

## 2. Python environment

```bash
sudo apt update
sudo apt install -y python3.12-venv
python3 -m venv venv
source venv/bin/activate
python --version
pip --version
pip install -r app/requirements.txt
```

- `sudo apt update` refreshes Ubuntu package metadata.
- `python3.12-venv` supplies the standard-library support required to create a Python 3.12 virtual environment on Ubuntu.
- `python3 -m venv venv` isolates project packages from system Python.
- `source venv/bin/activate` puts the environment's `python` and `pip` first in `PATH`.
- `pip install -r ...` installs the pinned Flask dependency.

**Session note:** the first `python3 -m venv venv` attempt failed because the matching `python3.12-venv` package was missing. The attempted package installation command is documented as the remediation; verify the package is installed on a fresh machine rather than assuming it is present.

## 3. Docker build and kind image loading

```bash
docker build -t project2-self-healing:v1 ./app
docker build -t project2-self-healing:v2 ./app
kind load docker-image project2-self-healing:v1 --name devops-project
kind load docker-image project2-self-healing:v2 --name devops-project
```

- `docker build` packages `app.py` and its dependency into a container image.
- `-t` assigns a local image name and tag.
- `./app` is the Docker build context; the Dockerfile copies `requirements.txt` and `app.py`.
- `kind load docker-image` copies the local image into the kind node's image store so the cluster can run it without pulling it from a registry.
- `--name devops-project` selects the existing kind cluster.

The v2 image is used for the invoice process-crash scenario. Image tags must match `k8s/deployments.yaml`.

## 4. Kubernetes namespace and deployment

```bash
kubectl create namespace project2
kubectl apply -f k8s/deployments.yaml
kubectl apply --dry-run=client -f k8s/deployments.yaml
kubectl get deployments,pods -n project2
kubectl get pods -n project2 -o wide
kubectl describe deployment invoice-service -n project2
```

| Command | Why |
|---|---|
| `kubectl create namespace project2` | Isolate Project 2 workloads from Project 1. |
| `kubectl apply -f ...` | Create/update all four Deployments from declarative YAML. |
| `kubectl apply --dry-run=client -f ...` | Validate manifest structure client-side without changing cluster resources. |
| `kubectl get deployments,pods -n project2` | Check rollout availability and pod status. |
| `kubectl get pods -o wide` | Include node/IP details during troubleshooting. |
| `kubectl describe deployment ...` | Inspect rollout, selectors, events and pod template details. |

The client dry-run was verified for all four Deployment objects. It is a client-side validation, not a full live admission or runtime test.

## 5. Application tests and failure simulation

```bash
kubectl exec deployment/invoice-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work")'

kubectl exec deployment/shipping-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work")'

kubectl exec deployment/order-service -n project2 -- \
  python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:5000/work", timeout=35)'
```

- `kubectl exec deployment/...` runs a command inside a selected pod for a controlled lab test.
- `python -c` makes an HTTP request from inside the container to its own Flask process.
- `/work` invokes the configured simulation.
- The order timeout is 35 seconds because the simulated hang sleeps for about 30 seconds.

A process-termination test can interrupt the `kubectl exec` session. Do not infer the actual container exit code solely from the exec client's exit code; inspect `kubectl describe pod` and `kubectl logs --previous`.

## 6. Logs and status investigation

```bash
kubectl logs deployment/invoice-service -n project2 --previous
kubectl logs deployment/payment-service -n project2 --tail=20
kubectl get pods -n project2
kubectl get pods -n project2 -o json
kubectl describe pod <pod-name> -n project2
```

- `--previous` retrieves logs from the previous terminated container instance.
- `--tail=20` limits output to the most recent 20 lines.
- `-o json` exposes structured Kubernetes status for programmatic inspection.
- `describe` includes container state, restart count, probes and recent events.

## 7. Python validation and engine execution

```bash
python -m py_compile app/app.py
python -m py_compile scripts/rca_engine.py
python -m py_compile scripts/recovery_engine.py
python scripts/rca_engine.py
python scripts/recovery_engine.py
```

- `py_compile` checks syntax without starting the app or modifying Kubernetes.
- `rca_engine.py` retrieves logs, matches configured signatures and writes the RCA JSON report.
- `recovery_engine.py` reads RCA findings and Kubernetes state, creates a conservative decision and writes the recovery-plan JSON report.
- Current recovery mode is dry-run; no Kubernetes resource is changed by this script.

## 8. Git and GitHub workflow

```bash
git rev-parse --show-toplevel
git status --short
git add .gitignore app/ k8s/ scripts/ reports/
git commit -m "Initial commit: intelligent Kubernetes self-healing project"
git branch -M main
git remote add origin https://github.com/avinashsrocks1-dot/project-2-intelligent-self-healing.git
gh auth login
gh auth status
gh auth setup-git
git push -u origin main
git status
git log -1 --oneline
```

| Command | Why |
|---|---|
| `git rev-parse --show-toplevel` | Confirm repository boundary before staging. |
| `git status --short` | Inspect exactly which files Git sees. |
| `git add ...` | Stage only intended project directories, not the whole home directory. |
| `git commit` | Save a local version-control checkpoint. |
| `git branch -M main` | Standardize default branch name. |
| `git remote add origin ...` | Connect local repository to GitHub. |
| `gh auth login` | Authenticate through GitHub CLI/browser. |
| `gh auth setup-git` | Configure Git to use GitHub CLI credentials for HTTPS operations. |
| `git push -u origin main` | Publish the branch and set upstream tracking. |
| `git status` | Verify clean/synchronized state. |

**Repository-boundary incident:** an initial accidental Git repository was created at `/home/devops-avi`, which exposed home-directory files in `git status`. It had no commits and no remotes. Its `.git` directory was renamed to `.git-backup-accidental-20261221`; a separate repository was then initialized inside the Project 2 folder. Do not delete that backup without a deliberate review.

## 9. Useful daily workflow

```bash
cd ~/DevOps-Projects/project-2-intelligent-self-healing
source venv/bin/activate
kubectl config current-context
kubectl get deployments,pods -n project2
python scripts/rca_engine.py
python scripts/recovery_engine.py
git status
```

Always verify the current Kubernetes context and namespace before running commands that can modify resources.
