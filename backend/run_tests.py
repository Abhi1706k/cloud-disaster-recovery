"""
Automated Validation Suite for the Cloud Disaster Recovery Dashboard.
Executes Test Cases 1 through 7 against the live Flask API and writes
test_results.json and test_results.csv in the project root.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
import requests

BASE_URL = "http://localhost:5000/api"
ROOT_DIR = Path(__file__).resolve().parent.parent


def run_all_tests() -> list[dict]:
    results = []

    # Start from a clean state
    reset_resp = requests.post(f"{BASE_URL}/reset", timeout=5)
    assert reset_resp.status_code == 200, f"Reset failed: {reset_resp.text}"

    # Test Case 1: Add 5 customer records
    initial_records = [
        {"customer_id": "CUST-101", "customer_name": "Aarav Sharma", "product": "Cloud Compute Plan", "email": "aarav.sharma@example.com"},
        {"customer_id": "CUST-102", "customer_name": "Priya Nair", "product": "Managed S3 Bucket", "email": "priya.nair@example.com"},
        {"customer_id": "CUST-103", "customer_name": "Rohan Kulkarni", "product": "AI Inference API", "email": "rohan.k@example.com"},
        {"customer_id": "CUST-104", "customer_name": "Sneha Patil", "product": "Cloud SQL Database", "email": "sneha.patil@example.com"},
        {"customer_id": "CUST-105", "customer_name": "Vikram Joshi", "product": "Backup Vault Pro", "email": "vikram.joshi@example.com"},
    ]
    for rec in initial_records:
        resp = requests.post(f"{BASE_URL}/records", json=rec, timeout=5)
        assert resp.status_code == 201, f"Failed adding {rec['customer_id']}: {resp.text}"

    rec_list = requests.get(f"{BASE_URL}/records", timeout=5).json()
    tc1_pass = rec_list["total_records"] == 5 and len(rec_list["records"]) == 5
    results.append({
        "test_case_id": "TC-01",
        "title": "Add Records",
        "expected_result": "All 5 records should appear in the dashboard.",
        "actual_result": f"Added 5 records; GET /api/records returned {rec_list['total_records']} records.",
        "status": "PASS" if tc1_pass else "FAIL",
    })

    # Test Case 2: Create Backup
    backup_resp = requests.post(f"{BASE_URL}/backup", timeout=5)
    backup_data = backup_resp.json()
    tc2_pass = (
        backup_resp.status_code == 200
        and backup_data.get("backup_status") == "AVAILABLE"
        and backup_data.get("records_backed_up") == 5
    )
    results.append({
        "test_case_id": "TC-02",
        "title": "Create Backup",
        "expected_result": "Backup should be created successfully with 5 records.",
        "actual_result": f"HTTP {backup_resp.status_code}; records_backed_up={backup_data.get('records_backed_up')}, time={backup_data.get('backup_time')}.",
        "status": "PASS" if tc2_pass else "FAIL",
    })

    # Test Case 3: Add 2 New Records after backup
    extra_records = [
        {"customer_id": "CUST-106", "customer_name": "Meera Iyer", "product": "Edge CDN", "email": "meera.iyer@example.com"},
        {"customer_id": "CUST-107", "customer_name": "Kabir Verma", "product": "Kubernetes Cluster", "email": "kabir.verma@example.com"},
    ]
    for rec in extra_records:
        resp = requests.post(f"{BASE_URL}/records", json=rec, timeout=5)
        assert resp.status_code == 201, f"Failed adding {rec['customer_id']}: {resp.text}"

    rec_list_after = requests.get(f"{BASE_URL}/records", timeout=5).json()
    tc3_pass = rec_list_after["total_records"] == 7
    results.append({
        "test_case_id": "TC-03",
        "title": "Add New Records",
        "expected_result": "Total records should become 7.",
        "actual_result": f"Added 2 additional records; total_records={rec_list_after['total_records']}.",
        "status": "PASS" if tc3_pass else "FAIL",
    })

    # Test Case 4: Simulate Failure
    fail_resp = requests.post(f"{BASE_URL}/failure", timeout=5)
    fail_data = fail_resp.json()
    status_during_failure = requests.get(f"{BASE_URL}/status", timeout=5).json()
    tc4_pass = (
        fail_resp.status_code == 200
        and status_during_failure["primary_status"] == "FAILED"
        and status_during_failure["backup_status"] == "AVAILABLE"
        and status_during_failure["records_backed_up"] == 5
    )
    results.append({
        "test_case_id": "TC-04",
        "title": "Simulate Failure",
        "expected_result": "Primary storage should become unavailable, and the backup should remain intact.",
        "actual_result": (
            f"primary_status={status_during_failure['primary_status']}, "
            f"backup_status={status_during_failure['backup_status']}, "
            f"records_backed_up={status_during_failure['records_backed_up']}."
        ),
        "status": "PASS" if tc4_pass else "FAIL",
    })

    # Test Case 7 (tested while primary storage is FAILED, before restore)
    invalid_resp = requests.post(
        f"{BASE_URL}/records",
        json={"customer_id": "CUST-999", "customer_name": "Blocked User", "product": "Test", "email": "blocked@example.com"},
        timeout=5,
    )
    invalid_data = invalid_resp.json()
    tc7_pass = invalid_resp.status_code == 503 and "FAILED" in invalid_data.get("error", "")

    # Test Case 5: Restore Backup
    restore_resp = requests.post(f"{BASE_URL}/restore", timeout=5)
    restore_data = restore_resp.json()
    tc5_pass = (
        restore_resp.status_code == 200
        and restore_data.get("primary_status") == "ACTIVE"
        and restore_data.get("records_recovered") == 5
    )
    results.append({
        "test_case_id": "TC-05",
        "title": "Restore Backup",
        "expected_result": "The original 5 records should be recovered.",
        "actual_result": (
            f"primary_status={restore_data.get('primary_status')}, "
            f"records_recovered={restore_data.get('records_recovered')}, "
            f"recovery_time_ms={restore_data.get('recovery_time_ms')} ms."
        ),
        "status": "PASS" if tc5_pass else "FAIL",
    })

    # Test Case 6: Verify Data Loss
    post_restore_status = requests.get(f"{BASE_URL}/status", timeout=5).json()
    post_restore_records = requests.get(f"{BASE_URL}/records", timeout=5).json()
    recovered_ids = {r["customer_id"] for r in post_restore_records["records"]}
    missing_ids = [cid for cid in ("CUST-106", "CUST-107") if cid not in recovered_ids]
    tc6_pass = (
        post_restore_status["records_recovered"] == 5
        and post_restore_status["records_lost_since_last_backup"] == 2
        and len(missing_ids) == 2
    )
    results.append({
        "test_case_id": "TC-06",
        "title": "Verify Data Loss",
        "expected_result": "5 records should be recovered, and 2 records added after the backup should be reported as missing.",
        "actual_result": (
            f"records_recovered={post_restore_status['records_recovered']}, "
            f"records_lost_since_last_backup={post_restore_status['records_lost_since_last_backup']}, "
            f"missing_ids={missing_ids}."
        ),
        "status": "PASS" if tc6_pass else "FAIL",
    })

    # Append Test Case 7 result in order 1..7
    results.append({
        "test_case_id": "TC-07",
        "title": "Invalid Operation",
        "expected_result": "The backend should reject the operation with a proper error message.",
        "actual_result": f"HTTP {invalid_resp.status_code}: {invalid_data.get('error')}",
        "status": "PASS" if tc7_pass else "FAIL",
    })

    return results


def main() -> int:
    try:
        results = run_all_tests()
    except Exception as exc:
        print(f"ERROR running tests: {exc}")
        return 1

    json_path = ROOT_DIR / "test_results.json"
    csv_path = ROOT_DIR / "test_results.csv"

    with json_path.open("w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["test_case_id", "title", "expected_result", "actual_result", "status"],
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"Wrote {json_path} and {csv_path}")
    for row in results:
        print(f"[{row['status']}] {row['test_case_id']} - {row['title']}: {row['actual_result']}")

    return 0 if all(r["status"] == "PASS" for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
