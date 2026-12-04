# Original AI Implementation Prompt

**Project:** Disaster Recovery for a Cloud Application  
**Student Name:** Abhishek Kshirsagar  
**USN:** SCFU424040  
**Subject:** Cloud Computing  
**Course:** B.Tech CSE (AI & ML), Semester V  
**Activity:** AI-Assisted Cloud Computing Implementation  

---

## Prompt Text

Develop a complete, working, and interactive Cloud Disaster Recovery System (**Cloud Disaster Recovery Dashboard**) that demonstrates how a cloud application can protect its data through backups and recover it after a storage failure.

### Technology Stack
- Frontend: React.js (HTML, CSS, modern responsive design)
- Backend: Python Flask
- Cloud service emulation: Floci with Amazon S3-compatible storage (dummy credentials, local endpoint; or clearly labelled local JSON storage simulation fallback)
- AWS SDK: Boto3
- Data format: JSON
- Local development environment: Windows

### Core Functionalities
1. **Add Data:** Form for synthetic customer records (`Customer ID`, `Customer Name`, `Product`, `Email`) stored in primary storage and displayed in a table.
2. **Create Backup:** Copy primary records to backup storage with a timestamp, displaying backup status, record count, and backup time.
3. **Simulate Storage Failure:** Safely simulate primary storage failure (`FAILED` status), disable normal write operations, show failure alert, and preserve backup storage.
4. **Restore Backup:** Retrieve the latest valid backup, restore records to primary storage, mark status `ACTIVE`, calculate recovery time in milliseconds, and report any records lost since the last backup.
5. **Recovery Information:** Display Total Records, Primary Storage Status, Backup Storage Status, Last Backup Time, Records Backed Up, Records Recovered, Records Lost Since Last Backup, and Recovery Time (ms), along with an RPO explanation that records added after the latest backup may not be recovered.

### Validation Test Cases
1. Add 5 customer records -> 5 records displayed.
2. Create backup -> backup created with 5 records.
3. Add 2 additional records -> total becomes 7.
4. Simulate primary storage failure -> primary becomes unavailable, backup remains intact.
5. Restore latest backup -> original 5 records recovered.
6. Verify data loss -> 5 recovered, 2 post-backup records reported as missing.
7. Attempt to add a record while primary storage is failed -> backend rejects the operation with a proper error message.
