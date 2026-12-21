from flask import Flask, jsonify
import os
import time
import logging
import random

app = Flask(__name__)

SERVICE_NAME = os.getenv("SERVICE_NAME", "unknown-service")
FAILURE_MODE = os.getenv("FAILURE_MODE", "normal")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

logger = logging.getLogger(__name__)


@app.route("/")
def home():
    return jsonify({
        "service": SERVICE_NAME,
        "status": "running",
        "failure_mode": FAILURE_MODE
    })


@app.route("/health")
def health():
    return jsonify({"status": "healthy"}), 200


@app.route("/work")
def work():
    if FAILURE_MODE == "crash":
        logger.error("SIMULATED_CRASH: Application failure detected")
        return jsonify({"error": "Simulated application crash"}), 500

    elif FAILURE_MODE == "process-crash":
        logger.critical("PROCESS_CRASH: Deliberately terminating application")
        os._exit(1)

    elif FAILURE_MODE == "hang":
        logger.error("SIMULATED_HANG: Application processing delayed")
        time.sleep(30)

    elif FAILURE_MODE == "timeout":
        logger.error("DEPENDENCY_TIMEOUT: External service unavailable")
        return jsonify({"error": "Dependency timeout"}), 504

    elif FAILURE_MODE == "intermittent":
        if random.random() < 0.5:
            logger.error("INTERMITTENT_ERROR: Temporary processing failure")
            return jsonify({"error": "Temporary failure"}), 500

    logger.info("REQUEST_SUCCESS: Application processed request")

    return jsonify({
        "service": SERVICE_NAME,
        "result": "success"
    })


if __name__ == "__main__":
    logger.info("Starting service: %s", SERVICE_NAME)

    app.run(
        host="0.0.0.0",
        port=5000
    )
