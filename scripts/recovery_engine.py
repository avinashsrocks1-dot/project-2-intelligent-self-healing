import json
import subprocess
from pathlib import Path
from datetime import datetime, timezone

RCA_FILE = Path("reports/latest_rca_report.json")
OUTPUT_FILE = Path("reports/latest_recovery_plan.json")

DRY_RUN = True
NAMESPACE = "project2"

RECOVERY_POLICIES = {
    "SIMULATED_CRASH": {
        "decision": "MANUAL_REVIEW",
        "reason": "HTTP 500 simulation, not a confirmed container crash.",
        "restart_allowed": False,
    },
    "DEPENDENCY_TIMEOUT": {
        "decision": "DO_NOT_RESTART",
        "reason": "Investigate the external dependency first.",
        "restart_allowed": False,
    },
    "INTERMITTENT_ERROR": {
        "decision": "MONITOR",
        "reason": "Track repeated failures before recovery.",
        "restart_allowed": False,
    },
    "SIMULATED_HANG": {
        "decision": "VALIDATE_RESPONSIVENESS",
        "reason": "Confirm application unresponsiveness before recovery.",
        "restart_allowed": False,
    },
}


def get_kubernetes_status(service):
    command = [
        "kubectl", "get", "pods",
        "-n", NAMESPACE,
        "-o", "json",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )

        data = json.loads(result.stdout)

    except (subprocess.CalledProcessError,
            subprocess.TimeoutExpired,
            json.JSONDecodeError) as error:
        return {
            "status_available": False,
            "reason": str(error),
        }

    matching_pods = [
        pod for pod in data.get("items", [])
        if pod["metadata"]["name"].startswith(service + "-")
    ]

    if not matching_pods:
        return {
            "status_available": False,
            "reason": "No matching Kubernetes pods found.",
        }

    restart_count = 0
    ready = True
    pod_details = []

    for pod in matching_pods:
        container_statuses = pod.get(
            "status", {}
        ).get("containerStatuses", [])

        for container in container_statuses:
            restart_count += container.get("restartCount", 0)

            if not container.get("ready", False):
                ready = False

            terminated = container.get("lastState", {}).get(
                "terminated", {}
            )

            if terminated:
                pod_details.append({
                    "last_termination_reason": terminated.get("reason"),
                    "exit_code": terminated.get("exitCode"),
                    "finished_at": terminated.get("finishedAt"),
                })

    return {
        "status_available": True,
        "pod_count": len(matching_pods),
        "restart_count": restart_count,
        "ready": ready,
        "phase": matching_pods[0].get("status", {}).get("phase"),
        "last_termination": pod_details,
    }


def main():
    if not RCA_FILE.exists():
        print("[ERROR] RCA report not found. Run the RCA engine first.")
        return

    rca_report = json.loads(RCA_FILE.read_text())

    recovery_plan = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "mode": "DRY_RUN" if DRY_RUN else "LIVE",
        "namespace": rca_report["namespace"],
        "services": [],
    }

    print("\n======================================")
    print(" PROJECT 2 - RECOVERY DECISION ENGINE")
    print("======================================")
    print(f"Mode: {recovery_plan['mode']}\n")

    for service_result in rca_report["services"]:
        service = service_result["service"]
        status = service_result["status"]

        if status == "LOG_RETRIEVAL_FAILED":
            decision = {
                "service": service,
                "decision": "INVESTIGATE_LOG_COLLECTION",
                "restart_allowed": False,
                "reason": "Unable to retrieve logs. Service health is unknown.",
            }

        elif not service_result["findings"]:
            decision = {
                "service": service,
                "decision": "NO_KNOWN_ERROR",
                "restart_allowed": False,
                "reason": "No configured error signature detected. This does not confirm service health.",
            }

        else:
            for finding in service_result["findings"]:
                signature = finding["signature"]

                if signature == "PROCESS_CRASH":
                    k8s_status = get_kubernetes_status(service)

                    if not k8s_status["status_available"]:
                        decision = {
                            "service": service,
                            "signature": signature,
                            "decision": "MANUAL_REVIEW",
                            "restart_allowed": False,
                            "reason": "Unable to verify Kubernetes recovery status.",
                            "kubernetes": k8s_status,
                        }

                    elif k8s_status["restart_count"] > 0:

                        if k8s_status["ready"] and k8s_status["phase"] == "Running":
                            decision = {
                                "service": service,
                                "signature": signature,
                                "decision": "KUBERNETES_RECOVERED",
                                "restart_allowed": False,
                                "reason": "Kubernetes restarted the container and the pod is now Running and Ready. No duplicate recovery required.",
                                "kubernetes": k8s_status,
                            }

                        else:
                            decision = {
                                "service": service,
                                "signature": signature,
                                "decision": "RESTARTED_BUT_UNHEALTHY",
                                "restart_allowed": False,
                                "reason": "A restart occurred, but the pod is not fully healthy. Manual investigation required.",
                                "kubernetes": k8s_status,
                            }

                    else:
                        decision = {
                            "service": service,
                            "signature": signature,
                            "decision": "MANUAL_REVIEW",
                            "restart_allowed": False,
                            "reason": "Process crash detected, but no container restart is recorded.",
                            "kubernetes": k8s_status,
                        }

                else:
                    policy = RECOVERY_POLICIES.get(signature)

                    if policy is None:
                        decision = {
                            "service": service,
                            "signature": signature,
                            "decision": "MANUAL_REVIEW",
                            "restart_allowed": False,
                            "reason": "No recovery policy configured.",
                        }
                    else:
                        decision = {
                            "service": service,
                            "signature": signature,
                            "decision": policy["decision"],
                            "restart_allowed": policy["restart_allowed"],
                            "reason": policy["reason"],
                        }

                break

        recovery_plan["services"].append(decision)

        print(f"Service   : {service}")
        print(f"Decision  : {decision['decision']}")
        print(f"Restart   : {decision['restart_allowed']}")
        print(f"Reason    : {decision['reason']}")
        print("--------------------------------------")

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(recovery_plan, indent=4))

    print("\nRecovery plan saved:", OUTPUT_FILE)
    print("No Kubernetes resources were modified.")


if __name__ == "__main__":
    main()
