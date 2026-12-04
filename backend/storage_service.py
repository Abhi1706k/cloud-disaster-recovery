"""
Storage and Disaster Recovery service for the Cloud Disaster Recovery Dashboard.

Supports:
1. Floci Amazon S3-compatible emulator (http://localhost:4566) via Boto3 with dummy credentials.
2. Safe Local JSON Storage Simulation fallback when Floci is not running/reachable.

Note: Never uses real AWS credentials or paid AWS resources.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StorageUnavailableError(Exception):
    """Raised when primary storage is in FAILED state."""


class ValidationError(Exception):
    """Raised when incoming record data fails validation."""


class DuplicateRecordError(Exception):
    """Raised when a Customer ID already exists in primary storage."""


class BackupNotFoundError(Exception):
    """Raised when no valid backup exists for restoration."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")


def _default_metadata() -> dict[str, Any]:
    return {
        "primary_status": "ACTIVE",
        "backup_status": "EMPTY",
        "last_backup_time": None,
        "last_backup_key": None,
        "records_backed_up": 0,
        "records_recovered": 0,
        "records_lost_since_last_backup": 0,
        "recovery_time_ms": 0.0,
        "records_at_failure": 0,
        "last_recovery_time": None,
    }


class DisasterRecoveryService:
    """Manages primary and backup storage operations for Disaster Recovery."""

    PRIMARY_KEY = "primary/customers.json"
    LATEST_BACKUP_KEY = "backups/latest.json"
    METADATA_KEY = "state/dr_metadata.json"

    def __init__(self) -> None:
        self.requested_mode = os.getenv("STORAGE_MODE", "auto").strip().lower()
        self.floci_endpoint = os.getenv("FLOCI_ENDPOINT_URL", "http://localhost:4566").strip()
        self.primary_bucket = os.getenv("PRIMARY_BUCKET", "cdr-primary-storage").strip()
        self.backup_bucket = os.getenv("BACKUP_BUCKET", "cdr-backup-storage").strip()

        base_dir = Path(__file__).resolve().parent
        self.local_primary_dir = base_dir / "simulated_storage" / "primary"
        self.local_backup_dir = base_dir / "simulated_storage" / "backup"
        self.local_primary_dir.mkdir(parents=True, exist_ok=True)
        (self.local_backup_dir / "backups").mkdir(parents=True, exist_ok=True)
        (self.local_backup_dir / "state").mkdir(parents=True, exist_ok=True)

        self.s3_client = None
        self.active_mode = "local_simulation"
        self._init_storage_backend()

    def _create_s3_client(self):
        return boto3.client(
            "s3",
            endpoint_url=self.floci_endpoint,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
            region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
            config=Config(
                s3={"addressing_style": "path"},
                connect_timeout=2,
                read_timeout=3,
                retries={"max_attempts": 1},
            ),
        )

    def _ensure_bucket(self, bucket_name: str) -> None:
        assert self.s3_client is not None
        try:
            self.s3_client.head_bucket(Bucket=bucket_name)
        except ClientError:
            self.s3_client.create_bucket(Bucket=bucket_name)

    def _init_storage_backend(self) -> None:
        if self.requested_mode == "local":
            self.active_mode = "local_simulation"
            return

        try:
            client = self._create_s3_client()
            client.list_buckets()
            self.s3_client = client
            self._ensure_bucket(self.primary_bucket)
            self._ensure_bucket(self.backup_bucket)
            self.active_mode = "floci_s3"
        except (BotoCoreError, ClientError, Exception):
            self.s3_client = None
            self.active_mode = "local_simulation"

    def storage_info(self) -> dict[str, Any]:
        if self.active_mode == "floci_s3":
            return {
                "storage_mode": "floci_s3",
                "storage_label": "Floci Amazon S3 Emulator (Boto3)",
                "is_simulation_fallback": False,
                "endpoint": self.floci_endpoint,
                "primary_location": f"s3://{self.primary_bucket}/{self.PRIMARY_KEY}",
                "backup_location": f"s3://{self.backup_bucket}/{self.LATEST_BACKUP_KEY}",
            }
        return {
            "storage_mode": "local_simulation",
            "storage_label": "Local JSON Storage Simulation (Floci Offline)",
            "is_simulation_fallback": True,
            "endpoint": "Local Filesystem (simulated_storage/)",
            "primary_location": "simulated_storage/primary/customers.json",
            "backup_location": "simulated_storage/backup/backups/latest.json",
        }

    # --- Low-level read/write helpers across Floci S3 and Local Simulation ---

    def _local_path(self, area: str, key: str) -> Path:
        root = self.local_primary_dir if area == "primary" else self.local_backup_dir
        relative = key.removeprefix("primary/") if area == "primary" else key
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def _read_json(self, area: str, key: str, default: Any) -> Any:
        bucket = self.primary_bucket if area == "primary" else self.backup_bucket
        if self.active_mode == "floci_s3" and self.s3_client is not None:
            try:
                response = self.s3_client.get_object(Bucket=bucket, Key=key)
                body = response["Body"].read().decode("utf-8")
                return json.loads(body)
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code in ("NoSuchKey", "404", "NoSuchBucket"):
                    return default
                raise
        path = self._local_path(area, key)
        if not path.exists():
            return default
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_json(self, area: str, key: str, data: Any) -> None:
        bucket = self.primary_bucket if area == "primary" else self.backup_bucket
        payload = json.dumps(data, indent=2)
        if self.active_mode == "floci_s3" and self.s3_client is not None:
            self.s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=payload.encode("utf-8"),
                ContentType="application/json",
            )
            return
        path = self._local_path(area, key)
        with path.open("w", encoding="utf-8") as fh:
            fh.write(payload)

    def _delete_key(self, area: str, key: str) -> None:
        bucket = self.primary_bucket if area == "primary" else self.backup_bucket
        if self.active_mode == "floci_s3" and self.s3_client is not None:
            try:
                self.s3_client.delete_object(Bucket=bucket, Key=key)
            except ClientError:
                pass
            return
        path = self._local_path(area, key)
        if path.exists():
            path.unlink()

    def _get_metadata(self) -> dict[str, Any]:
        meta = _default_metadata()
        stored = self._read_json("backup", self.METADATA_KEY, {})
        if isinstance(stored, dict):
            meta.update(stored)
        return meta

    def _save_metadata(self, meta: dict[str, Any]) -> None:
        self._write_json("backup", self.METADATA_KEY, meta)

    # --- Public DR Operations ---

    def get_records(self) -> dict[str, Any]:
        meta = self._get_metadata()
        if meta["primary_status"] == "FAILED":
            return {
                "records": [],
                "primary_status": "FAILED",
                "total_records": 0,
                "message": "Primary storage is currently FAILED and unavailable.",
            }
        records = self._read_json("primary", self.PRIMARY_KEY, [])
        return {
            "records": records,
            "primary_status": "ACTIVE",
            "total_records": len(records),
            "message": "Records fetched successfully.",
        }

    def add_record(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValidationError("Request body must be a JSON object.")

        customer_id = str(payload.get("customer_id", "")).strip()
        customer_name = str(payload.get("customer_name", "")).strip()
        product = str(payload.get("product", "")).strip()
        email = str(payload.get("email", "")).strip()

        if not customer_id:
            raise ValidationError("Customer ID is required.")
        if not customer_name:
            raise ValidationError("Customer Name is required.")
        if not product:
            raise ValidationError("Product is required.")
        if not email or not EMAIL_REGEX.match(email):
            raise ValidationError("A valid Email address is required.")

        meta = self._get_metadata()
        if meta["primary_status"] == "FAILED":
            raise StorageUnavailableError(
                "Operation rejected: Primary storage is FAILED. Restore a backup before adding new records."
            )

        records = self._read_json("primary", self.PRIMARY_KEY, [])
        if any(str(r.get("customer_id", "")).lower() == customer_id.lower() for r in records):
            raise DuplicateRecordError(f"Customer ID '{customer_id}' already exists in primary storage.")

        new_record = {
            "customer_id": customer_id,
            "customer_name": customer_name,
            "product": product,
            "email": email,
            "created_at": _utc_now_iso(),
        }
        records.append(new_record)
        self._write_json("primary", self.PRIMARY_KEY, records)

        return {
            "record": new_record,
            "total_records": len(records),
            "message": f"Record '{customer_id}' saved to primary storage.",
        }

    def create_backup(self) -> dict[str, Any]:
        meta = self._get_metadata()
        if meta["primary_status"] == "FAILED":
            raise StorageUnavailableError(
                "Cannot create backup: Primary storage is FAILED and unavailable."
            )

        records = self._read_json("primary", self.PRIMARY_KEY, [])
        now_iso = _utc_now_iso()
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        snapshot_key = f"backups/backup_{stamp}.json"

        backup_payload = {
            "backup_id": f"backup_{stamp}",
            "backup_time": now_iso,
            "record_count": len(records),
            "records": records,
        }

        self._write_json("backup", snapshot_key, backup_payload)
        self._write_json("backup", self.LATEST_BACKUP_KEY, backup_payload)

        meta["backup_status"] = "AVAILABLE"
        meta["last_backup_time"] = now_iso
        meta["last_backup_key"] = snapshot_key
        meta["records_backed_up"] = len(records)
        meta["records_lost_since_last_backup"] = 0
        meta["records_at_failure"] = 0
        self._save_metadata(meta)

        return {
            "backup_status": "AVAILABLE",
            "backup_id": backup_payload["backup_id"],
            "backup_time": now_iso,
            "records_backed_up": len(records),
            "backup_key": snapshot_key,
            "message": f"Backup created successfully with {len(records)} record(s).",
        }

    def simulate_failure(self) -> dict[str, Any]:
        meta = self._get_metadata()
        if meta["primary_status"] == "FAILED":
            return {
                "primary_status": "FAILED",
                "backup_status": meta["backup_status"],
                "records_lost_since_last_backup": meta["records_lost_since_last_backup"],
                "message": "Primary storage is already in FAILED state. Backup data remains preserved.",
            }

        current_records = self._read_json("primary", self.PRIMARY_KEY, [])
        records_count = len(current_records)

        if meta["last_backup_time"] is not None:
            lost_count = max(0, records_count - int(meta["records_backed_up"]))
        else:
            lost_count = records_count

        # Safe software simulation: clear simulated primary storage bucket/file only
        self._write_json("primary", self.PRIMARY_KEY, [])

        meta["primary_status"] = "FAILED"
        meta["records_at_failure"] = records_count
        meta["records_lost_since_last_backup"] = lost_count
        self._save_metadata(meta)

        return {
            "primary_status": "FAILED",
            "backup_status": meta["backup_status"],
            "records_at_failure": records_count,
            "records_lost_since_last_backup": lost_count,
            "message": (
                "Simulated primary storage failure! Primary storage is now FAILED and inaccessible. "
                "Backup storage remains intact."
            ),
        }

    def restore_backup(self) -> dict[str, Any]:
        start_time = time.perf_counter()
        meta = self._get_metadata()

        latest_backup = self._read_json("backup", self.LATEST_BACKUP_KEY, None)
        if not latest_backup or "records" not in latest_backup:
            raise BackupNotFoundError(
                "No valid backup found in backup storage. Create a backup before restoring."
            )

        restored_records = latest_backup.get("records", [])
        if meta["primary_status"] == "FAILED":
            baseline_count = int(meta.get("records_at_failure", len(restored_records)))
        else:
            current_records = self._read_json("primary", self.PRIMARY_KEY, [])
            baseline_count = len(current_records)

        self._write_json("primary", self.PRIMARY_KEY, restored_records)

        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
        recovered_count = len(restored_records)
        lost_count = max(0, baseline_count - recovered_count)

        meta["primary_status"] = "ACTIVE"
        meta["records_recovered"] = recovered_count
        meta["records_lost_since_last_backup"] = lost_count
        meta["recovery_time_ms"] = elapsed_ms
        meta["last_recovery_time"] = _utc_now_iso()
        self._save_metadata(meta)

        loss_note = (
            f" {lost_count} record(s) added after the last backup could not be recovered."
            if lost_count > 0
            else " Zero data loss."
        )

        return {
            "primary_status": "ACTIVE",
            "recovery_status": "RECOVERED",
            "records_recovered": recovered_count,
            "records_lost_since_last_backup": lost_count,
            "recovery_time_ms": elapsed_ms,
            "backup_time": latest_backup.get("backup_time"),
            "records": restored_records,
            "message": f"Restored {recovered_count} record(s) in {elapsed_ms} ms.{loss_note}",
        }

    def get_status(self) -> dict[str, Any]:
        meta = self._get_metadata()
        if meta["primary_status"] == "FAILED":
            total_records = 0
        else:
            total_records = len(self._read_json("primary", self.PRIMARY_KEY, []))

        unbacked_changes = (
            max(0, total_records - int(meta["records_backed_up"]))
            if meta["primary_status"] == "ACTIVE" and meta["last_backup_time"] is not None
            else (total_records if meta["primary_status"] == "ACTIVE" else 0)
        )

        return {
            "total_records": total_records,
            "primary_status": meta["primary_status"],
            "backup_status": meta["backup_status"],
            "last_backup_time": meta["last_backup_time"],
            "last_backup_key": meta["last_backup_key"],
            "records_backed_up": meta["records_backed_up"],
            "records_recovered": meta["records_recovered"],
            "records_lost_since_last_backup": meta["records_lost_since_last_backup"],
            "unbacked_records_at_risk": unbacked_changes,
            "recovery_time_ms": meta["recovery_time_ms"],
            "last_recovery_time": meta["last_recovery_time"],
            "storage": self.storage_info(),
        }

    def reset_demo(self) -> dict[str, Any]:
        """Resets simulated primary, backup, and metadata state for clean demos/tests."""
        self._write_json("primary", self.PRIMARY_KEY, [])
        self._delete_key("backup", self.LATEST_BACKUP_KEY)
        self._save_metadata(_default_metadata())
        return {
            "message": "Demo environment reset to initial ACTIVE state.",
            "status": self.get_status(),
        }
