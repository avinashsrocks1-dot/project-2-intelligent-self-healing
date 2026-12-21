import subprocess
import re
import json
from datetime import datetime, timezone
from pathlib import Path

NAMESPACE = "project2"

SERVICES = [
    "invoice-service",
    "order-service",
    "shipping-service",
    "payment-service",
]

ERROR_RULES = {
    "PROCESS_CRASH": {
        "category": "Container process termination",
        "severity": "CRITICAL",
        "action": "Check Kubernetes restart count and previous container logs. Avoid duplicate recovery if Kubernetes has already restarted the container.",
    },
    "SIMULATED_CRASH": {
        "category": "Application failure",
        "severity": "HIGH",
        "action": "Investigate application failure; validate before recovery.",
    },
    "DEPENDENCY_TIMEOUT": {
        "category": "Dependency failure",
        "severity": "MEDIUM",
        "action": "Check external dependency; do not blindly restart the pod.",
    },
    "INTERMITTENT_ERROR": {
        "category": "Intermittent application failure",
        "severity": "MEDIUM",
        "action": "Monitor error frequency and investigate repeated failures.",
    },
    "SIMULATED_HANG": {
        "category": "Application hang",
        "severity": "HIGH",
        "action": "Check request latency and application responsiveness.",
    },
}


def get_logs(service):
    logs = []
    retrieval_errors = []

    commands = [
        [
            "kubectl", "logs",
            f"deployment/{service}",
            "-n", NAMESPACE,
            "--since=30m",
            "--tail=200",
        ],
        [
            "kubectl", "logs",
            f"deployment/{service}",
            "-n", NAMESPACE,
            "--previous",
            "--tail=200",
        ],
    ]

    for index, command in enumerate(commands):
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=20,
                check=True,
            )

            if result.stdout.strip():
                logs.append(result.stdout)

        except subprocess.CalledProcessError as error:
            message = error.stderr.strip() or "No log output available"

            if index == 0:
                retrieval_errors.append(message)

        except subprocess.TimeoutExpired:
            retrieval_errors.append("Log retrieval timed out")

    if not logs and retrieval_errors:
        return "", False

    return "\n".join(logs), True


def analyze_logs(service, logs, retrieval_success):
    if not retrieval_success:
        return {
            "service": service,
            "status": "LOG_RETRIEVAL_FAILED",
            "findings": [],
        }

    findings = []

    for signature, details in ERROR_RULES.items():
        matches = re.findall(signature, logs)

        if matches:
            findings.append({
                "signature": signature,
                "count": len(matches),
                "category": details["category"],
                "severity": details["severity"],
                "recommended_action": details["action"],
            })

    return {
        "service": service,
        "status": "ISSUE_DETECTED" if findings else "NO_KNOWN_ERROR",
        "findings": findings,
    }


def main():
    report = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "namespace": NAMESPACE,
        "monitoring_window": "30 minutes",
        "services": [],
    }

    print("\n======================================")
    print(" PROJECT 2 - LOG BASED RCA ENGINE")
    print("======================================\n")

    for service in SERVICES:
        print(f"[INFO] Analyzing {service}...")

        logs, retrieval_success = get_logs(service)
        result = analyze_logs(service, logs, retrieval_success)

        report["services"].append(result)

        print(f"Status: {result['status']}")

        for finding in result["findings"]:
            print(f"  Error       : {finding['signature']}")
            print(f"  Category    : {finding['category']}")
            print(f"  Severity    : {finding['severity']}")
            print(f"  Occurrences : {finding['count']}")
            print(f"  Action      : {finding['recommended_action']}")
            print()

    output = Path("reports/latest_rca_report.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=4))

    print("======================================")
    print(f"RCA report saved: {output}")
    print("======================================")


if __name__ == "__main__":
    main()
