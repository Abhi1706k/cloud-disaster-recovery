# Disaster Recovery for a Cloud Application — Cloud Disaster Recovery Dashboard

## 1. Student Details
- **Student Name:** Abhishek Kshirsagar
- **USN:** SCFU424040
- **Subject:** Cloud Computing
- **Course:** B.Tech CSE (AI & ML), Semester V
- **Activity:** AI-Assisted Cloud Computing Implementation

---

## 2. Project Introduction
Cloud applications must remain resilient against storage outages, accidental deletions, and hardware failures. This project implements a working **Cloud Disaster Recovery Dashboard** that demonstrates how a web application protects customer records using point-in-time backups, handles primary storage outages safely, restores data from backup storage, and measures key disaster recovery metrics such as **Recovery Time** and **Data Loss (Recovery Point Objective — RPO)**.

---

## 3. Problem Statement
In a cloud application, storing all business data in a single primary storage location creates a single point of failure. If primary storage fails or becomes corrupted, unsaved or unbacked-up data is permanently lost and normal operations halt. Organizations need a reliable backup and restoration workflow that isolates backup data from primary storage failures and recovers operations quickly while clearly tracking any data loss between the last backup and the failure event.

---

## 4. Objectives
- Build an interactive React dashboard and Python Flask REST API for managing customer records.
- Integrate Amazon S3-compatible object storage using **Floci** (`http://localhost:4566`) and the **Boto3** SDK with dummy credentials (with a clearly labelled Local JSON Storage Simulation fallback when Floci is offline).
- Implement real backend operations for **Add Data**, **Create Backup**, **Simulate Failure**, and **Restore Backup**.
- Track and display live recovery metrics: total records, primary/backup status, last backup time, records backed up, records recovered, records lost since last backup, and recovery time in milliseconds.
- Validate all 7 disaster recovery test cases end-to-end.

---

## 5. Technologies Used
- **Frontend:** React.js (Vite), HTML5, CSS3, Lucide Icons
- **Backend:** Python Flask, Flask-CORS
- **Cloud Emulation:** Floci (local Amazon S3-compatible emulator at `http://localhost:4566`)
- **AWS SDK:** Boto3 / Botocore (configured strictly with dummy credentials — zero paid AWS resources)
- **Data Format:** JSON
- **Environment:** Windows 10/11

---

## 6. System Architecture

![Cloud Disaster Recovery Architecture Diagram](docs/architecture-diagram.svg)

```text
User
  ↓
React Dashboard (Port 5173)
  ↓
Python Flask Backend (REST API, Port 5000)
  ↓
Primary Storage (Amazon S3 via Floci / Local JSON Simulation)
  ↓
Backup Storage (Amazon S3 via Floci / Local JSON Simulation)
```

### Disaster Recovery Lifecycle
```text
Data Creation → Primary Storage → Backup Creation → Simulated Failure → Backup Restoration → Recovered Data
```

### Simulated System vs. Production AWS Disaster Recovery Architecture
| Aspect | This Academic Project (Floci / Local Simulation) | Production AWS Disaster Recovery |
| :--- | :--- | :--- |
| **Object Storage** | Local Floci S3 emulator (`localhost:4566`) or local JSON files | Amazon S3 with Cross-Region Replication (CRR) & S3 Versioning |
| **Credentials** | Dummy local keys (`test` / `test`) | IAM Roles, KMS encryption keys, and least-privilege policies |
| **Backup Trigger** | Manual button click (`Create Backup`) | Automated schedules via AWS Backup, EventBridge, or Lambda |
| **Failover & Availability** | Single Flask server + simulated `FAILED` flag | Multi-AZ / Multi-Region Route 53 health checks & Auto Scaling |
| **Durability & Cost** | Free, safe local development on Windows | 99.999999999% (11 nines) durability with S3 Glacier/IA lifecycle rules |

---

## 7. Features
- **Add Customer Records:** Validated form (`Customer ID`, `Customer Name`, `Product`, `Email`) stored in primary storage and displayed in a responsive table.
- **Create Timestamped Backup:** Copies primary storage records into isolated backup storage (`cdr-backup-storage`) with timestamp metadata.
- **Safe Storage Failure Simulation:** Marks primary storage as `FAILED`, disables normal write operations, rejects API writes with HTTP `503`, and keeps backup data untouched.
- **Backup Restoration & Timing:** Restores the latest valid backup to primary storage, switches status back to `ACTIVE`, measures recovery time in milliseconds, and calculates records lost since the last backup.
- **Live Recovery Metrics & RPO Warning:** Displays all 8 required metrics and clearly explains why records added after the latest backup cannot be recovered.

---

## 8. Project Folder Structure
```text
cloud-disaster-recovery/
├── backend/
│   ├── app.py                  # Flask REST API endpoints
│   ├── storage_service.py      # Floci S3 (Boto3) & Local JSON storage logic
│   ├── run_tests.py            # Automated validation script for TC-01 to TC-07
│   ├── requirements.txt        # Python dependencies
│   └── .env.example            # Sample local environment configuration
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js          # Proxies /api requests to Flask (:5000)
│   └── src/
│       ├── api.js              # Frontend API client
│       ├── App.jsx             # Cloud Disaster Recovery Dashboard UI
│       ├── index.css           # Dark blue, white & light blue responsive styling
│       └── main.jsx
├── docs/
│   └── architecture-diagram.svg
├── screenshots/                # Screenshots of normal, failure, and restored states
├── ORIGINAL_PROMPT.md          # Original AI prompt used for this activity
├── test_results.csv            # Executed test case results (CSV)
├── test_results.json           # Executed test case results (JSON)
├── .gitignore
└── README.md
```

---

## 9. Installation & Setup Instructions

### Prerequisites (Windows)
1. **Python 3.10+** (`python --version`)
2. **Node.js 18+ & npm** (`node --version`, `npm --version`)
3. **Floci** (optional for S3 emulation; if unavailable, the backend automatically uses the clearly labelled Local JSON Storage Simulation)

### Backend Setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

### Frontend Setup
```powershell
cd frontend
npm install
```

---

## 10. How to Configure Floci (Amazon S3 Emulator)
1. **Standalone Windows Binary (No Docker Required — Configured on This Machine):**
   - Download `floci-aws-windows-amd64.exe` from Floci GitHub Releases to `C:\Users\HP\AppData\Local\floci\bin\floci-aws.exe`.
   - Start Floci directly in a terminal:
     ```powershell
     C:\Users\HP\AppData\Local\floci\bin\floci-aws.exe
     ```
2. **Alternative — Floci CLI with Docker:**
   ```powershell
   irm https://floci.io/install.ps1 | iex
   floci start
   ```
3. Ensure `backend\.env` uses dummy credentials and local endpoint:
   ```env
   STORAGE_MODE=auto
   FLOCI_ENDPOINT_URL=http://localhost:4566
   AWS_ACCESS_KEY_ID=test
   AWS_SECRET_ACCESS_KEY=test
   AWS_DEFAULT_REGION=us-east-1
   ```
4. When Floci is running on port `4566`, the Flask backend automatically connects via **Boto3** and creates `cdr-primary-storage` and `cdr-backup-storage` buckets. If Floci is not running, `STORAGE_MODE=auto` switches cleanly to **Local JSON Storage Simulation** and labels this on the dashboard.

---

## 11. How to Run the Application

### 1. Run the Backend
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python app.py
```
The Flask API runs at `http://localhost:5000`.

### 2. Run the Frontend
Open a second terminal:
```powershell
cd frontend
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 12. How to Perform Backup and Recovery
1. **Add Data:** Fill out Customer ID, Customer Name, Product, and Email and click **Add Record**.
2. **Create Backup:** Click **Create Backup** to snapshot all primary records into backup storage.
3. **Add Post-Backup Data (Optional RPO Demo):** Add 2 more records after the backup.
4. **Simulate Failure:** Click **Simulate Failure**. Primary storage turns `FAILED`, records become unavailable, and normal writes are blocked.
5. **Restore Backup:** Click **Restore Backup**. The latest backup is restored, Primary Status returns to `ACTIVE`, Recovery Time (ms) is displayed, and any records added after the last backup are reported under **Records Lost Since Backup**.

---

## 13. Testing Results

All 7 validation test cases were executed against the live Flask backend connected to the **Floci Amazon S3 Emulator (`http://localhost:4566`)** using `backend/run_tests.py` and verified through the React Dashboard UI. Full machine-readable outputs are saved in `test_results.json` and `test_results.csv`.

| Test Case | Description | Expected Result | Actual Result | Status |
| :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Add 5 customer records | All 5 records appear in the dashboard | Added 5 records; `GET /api/records` returned 5 records | **PASS** |
| **TC-02** | Create Backup | Backup created successfully with 5 records | HTTP 200; `records_backed_up=5`, backup timestamp recorded | **PASS** |
| **TC-03** | Add 2 new records after backup | Total records becomes 7 | Added 2 additional records; `total_records=7` | **PASS** |
| **TC-04** | Simulate primary storage failure | Primary becomes unavailable; backup stays intact | `primary_status=FAILED`, `backup_status=AVAILABLE`, `records_backed_up=5` | **PASS** |
| **TC-05** | Restore latest backup | Original 5 records recovered | `primary_status=ACTIVE`, `records_recovered=5`, `recovery_time_ms=10.42 ms` | **PASS** |
| **TC-06** | Verify data loss | 5 recovered; 2 post-backup records missing | `records_recovered=5`, `records_lost_since_last_backup=2`, missing `['CUST-106', 'CUST-107']` | **PASS** |
| **TC-07** | Invalid operation while FAILED | Backend rejects operation with error message | HTTP 503: `Operation rejected: Primary storage is FAILED. Restore a backup before adding new records.` | **PASS** |

### Dashboard Screenshots
- **Normal Operation:** [01_normal_operation.png](screenshots/01_normal_operation.png)
- **Failure Simulation:** [02_failure_simulation.png](screenshots/02_failure_simulation.png)
- **Successful Restoration:** [03_successful_restoration.png](screenshots/03_successful_restoration.png)

---

## 14. Limitations
- Single-node local architecture without automated scheduled cron backups.
- Uses synchronous JSON object overwrites rather than incremental block-level snapshots.
- No multi-user authentication (designed for single-student academic demonstration).

---

## 15. Conclusion
This project successfully demonstrates the core principles of **Cloud Disaster Recovery**: isolating backups from primary storage, safeguarding operations during storage outages, measuring recovery time, and illustrating the impact of Recovery Point Objective (RPO) on data created between backups.
