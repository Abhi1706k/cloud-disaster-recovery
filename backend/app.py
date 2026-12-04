"""
Flask REST API for the Cloud Disaster Recovery Dashboard.

Student: Abhishek Kshirsagar (USN: SCFU424040)
Subject: Cloud Computing — B.Tech CSE (AI & ML), Semester V
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

from storage_service import (
    BackupNotFoundError,
    DisasterRecoveryService,
    DuplicateRecordError,
    StorageUnavailableError,
    ValidationError,
)

load_dotenv()

app = Flask(__name__)
CORS(app)

dr_service = DisasterRecoveryService()


@app.get("/api/health")
def health_check():
    return jsonify({"status": "ok", "storage": dr_service.storage_info()}), 200


@app.get("/api/records")
def get_records():
    try:
        result = dr_service.get_records()
        return jsonify(result), 200
    except Exception as exc:
        return jsonify({"error": f"Failed to fetch records: {exc}"}), 500


@app.post("/api/records")
def add_record():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Invalid or missing JSON request body."}), 400
    try:
        result = dr_service.add_record(payload)
        return jsonify(result), 201
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    except DuplicateRecordError as exc:
        return jsonify({"error": str(exc)}), 409
    except StorageUnavailableError as exc:
        return jsonify({"error": str(exc), "primary_status": "FAILED"}), 503
    except Exception as exc:
        return jsonify({"error": f"Unexpected server error: {exc}"}), 500


@app.post("/api/backup")
def create_backup():
    try:
        result = dr_service.create_backup()
        return jsonify(result), 200
    except StorageUnavailableError as exc:
        return jsonify({"error": str(exc), "primary_status": "FAILED"}), 503
    except Exception as exc:
        return jsonify({"error": f"Failed to create backup: {exc}"}), 500


@app.post("/api/failure")
def simulate_failure():
    try:
        result = dr_service.simulate_failure()
        return jsonify(result), 200
    except Exception as exc:
        return jsonify({"error": f"Failed to simulate failure: {exc}"}), 500


@app.post("/api/restore")
def restore_backup():
    try:
        result = dr_service.restore_backup()
        return jsonify(result), 200
    except BackupNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:
        return jsonify({"error": f"Failed to restore backup: {exc}"}), 500


@app.get("/api/status")
def get_status():
    try:
        result = dr_service.get_status()
        return jsonify(result), 200
    except Exception as exc:
        return jsonify({"error": f"Failed to fetch status: {exc}"}), 500


@app.post("/api/reset")
def reset_demo():
    try:
        result = dr_service.reset_demo()
        return jsonify(result), 200
    except Exception as exc:
        return jsonify({"error": f"Failed to reset demo state: {exc}"}), 500


if __name__ == "__main__":
port = int(os.getenv("PORT", os.getenv("FLASK_PORT", "5000")))    info = dr_service.storage_info()
    print("=" * 60)
    print("Cloud Disaster Recovery Backend Starting")
    print(f"Storage Mode : {info['storage_label']}")
    print(f"Endpoint     : {info['endpoint']}")
    print(f"API URL      : http://localhost:{port}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=False)
