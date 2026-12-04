import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  Archive,
  CheckCircle2,
  Clock,
  Cloud,
  Database,
  HardDrive,
  Info,
  PlusCircle,
  RefreshCw,
  RotateCcw,
  ServerCrash,
  ShieldAlert,
  ShieldCheck,
  Timer,
  Users,
} from 'lucide-react';
import { api } from './api';

const INITIAL_STATUS = {
  total_records: 0,
  primary_status: 'ACTIVE',
  backup_status: 'EMPTY',
  last_backup_time: null,
  records_backed_up: 0,
  records_recovered: 0,
  records_lost_since_last_backup: 0,
  unbacked_records_at_risk: 0,
  recovery_time_ms: 0,
  storage: {
    storage_mode: 'local_simulation',
    storage_label: 'Connecting to backend...',
    is_simulation_fallback: true,
    endpoint: '',
  },
};

export default function App() {
  const [records, setRecords] = useState([]);
  const [status, setStatus] = useState(INITIAL_STATUS);
  const [loading, setLoading] = useState(false);
  const [notification, setNotification] = useState(null);

  const [form, setForm] = useState({
    customer_id: '',
    customer_name: '',
    product: '',
    email: '',
  });

  const isPrimaryFailed = status.primary_status === 'FAILED';
  const hasBackup = status.backup_status === 'AVAILABLE';

  const notify = (type, message) => {
    setNotification({ type, message });
  };

  const refreshAll = async () => {
    try {
      const [recordsRes, statusRes] = await Promise.all([
        api.getRecords(),
        api.getStatus(),
      ]);
      setRecords(recordsRes.records || []);
      setStatus(statusRes);
    } catch (err) {
      notify('error', `Backend connection error: ${err.message}`);
    }
  };

  useEffect(() => {
    refreshAll();
  }, []);

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleAddRecord = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await api.addRecord(form);
      setForm({ customer_id: '', customer_name: '', product: '', email: '' });
      notify('success', res.message);
      await refreshAll();
    } catch (err) {
      notify('error', err.message);
      await refreshAll();
    } finally {
      setLoading(false);
    }
  };

  const handleTestRejectedWrite = async () => {
    setLoading(true);
    try {
      await api.addRecord({
        customer_id: 'TEST-999',
        customer_name: 'Test Blocked User',
        product: 'Cloud Storage',
        email: 'blocked@example.com',
      });
    } catch (err) {
      notify('error', `Backend Rejected Write (Expected): ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateBackup = async () => {
    setLoading(true);
    try {
      const res = await api.createBackup();
      notify(
        'success',
        `${res.message} Backup Time: ${res.backup_time}`
      );
      await refreshAll();
    } catch (err) {
      notify('error', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleSimulateFailure = async () => {
    setLoading(true);
    try {
      const res = await api.simulateFailure();
      notify('error', res.message);
      await refreshAll();
    } catch (err) {
      notify('error', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRestoreBackup = async () => {
    setLoading(true);
    try {
      const res = await api.restoreBackup();
      notify('success', res.message);
      await refreshAll();
    } catch (err) {
      notify('error', err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleResetDemo = async () => {
    setLoading(true);
    try {
      const res = await api.resetDemo();
      notify('info', res.message);
      await refreshAll();
    } catch (err) {
      notify('error', err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-shell">
      {/* Top Header */}
      <header className="top-header">
        <div className="header-inner">
          <div className="brand-group">
            <div className="brand-icon">
              <Cloud size={26} />
            </div>
            <div>
              <h1 className="brand-title">Cloud Disaster Recovery Dashboard</h1>
              <p className="brand-subtitle">
                Project: Disaster Recovery for a Cloud Application
              </p>
            </div>
          </div>

          <div className="student-card">
            <div className="student-name">Abhishek Kshirsagar | USN: SCFU424040</div>
            <div className="student-meta">
              B.Tech CSE (AI &amp; ML), Semester V — Cloud Computing
            </div>
          </div>
        </div>
      </header>

      <main className="main-container">
        {/* Cloud / Storage Backend Indicator */}
        <section className="env-strip">
          <div className="env-info">
            <HardDrive size={18} color="#2563eb" />
            <strong>Storage Backend:</strong>
            <span
              className={`mode-pill ${
                status.storage?.storage_mode === 'floci_s3' ? 'floci' : 'local'
              }`}
            >
              {status.storage?.storage_label}
            </span>
          </div>
          <div className="endpoint-text">
            Endpoint: {status.storage?.endpoint || 'Checking...'}
          </div>
        </section>

        {/* Notification Banner */}
        {notification && (
          <div className={`alert-banner ${notification.type}`} role="alert">
            <div className="alert-content">
              {notification.type === 'success' && <CheckCircle2 size={20} />}
              {notification.type === 'error' && <AlertTriangle size={20} />}
              {notification.type === 'info' && <Info size={20} />}
              <span>{notification.message}</span>
            </div>
            <button
              className="alert-close"
              onClick={() => setNotification(null)}
              aria-label="Close notification"
            >
              ×
            </button>
          </div>
        )}

        {/* 8 Recovery & Storage Metric Cards */}
        <section className="metrics-grid" aria-label="Recovery Metrics">
          <div className="metric-card">
            <div className="metric-header">
              <span>Total Records</span>
              <Users size={16} className="metric-icon" />
            </div>
            <div className="metric-value">{status.total_records}</div>
            <div className="metric-sub">
              {isPrimaryFailed
                ? 'Primary storage offline'
                : `${status.unbacked_records_at_risk} not yet backed up`}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Primary Storage Status</span>
              <Database size={16} className="metric-icon" />
            </div>
            <div>
              <span
                className={`status-badge ${
                  isPrimaryFailed ? 'failed' : 'active'
                }`}
              >
                {isPrimaryFailed ? (
                  <ShieldAlert size={15} />
                ) : (
                  <ShieldCheck size={15} />
                )}
                {status.primary_status}
              </span>
            </div>
            <div className="metric-sub">
              {isPrimaryFailed
                ? 'Read/write operations halted'
                : 'Accepting customer records'}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Backup Storage Status</span>
              <Archive size={16} className="metric-icon" />
            </div>
            <div>
              <span
                className={`status-badge ${
                  hasBackup ? 'available' : 'empty'
                }`}
              >
                {status.backup_status}
              </span>
            </div>
            <div className="metric-sub">
              {hasBackup
                ? 'Isolated backup preserved'
                : 'No backup created yet'}
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Last Backup Time</span>
              <Clock size={16} className="metric-icon" />
            </div>
            <div className="metric-value small-text">
              {status.last_backup_time || 'Never'}
            </div>
            <div className="metric-sub">Point-in-time snapshot</div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Records Backed Up</span>
              <Archive size={16} className="metric-icon" />
            </div>
            <div className="metric-value">{status.records_backed_up}</div>
            <div className="metric-sub">Stored in backup bucket</div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Records Recovered</span>
              <RotateCcw size={16} className="metric-icon" />
            </div>
            <div className="metric-value">{status.records_recovered}</div>
            <div className="metric-sub">Restored from latest backup</div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Records Lost Since Backup</span>
              <AlertTriangle size={16} className="metric-icon" />
            </div>
            <div
              className="metric-value"
              style={{
                color:
                  status.records_lost_since_last_backup > 0
                    ? '#b91c1c'
                    : 'var(--navy-900)',
              }}
            >
              {status.records_lost_since_last_backup}
            </div>
            <div className="metric-sub">
              Records added after last backup
            </div>
          </div>

          <div className="metric-card">
            <div className="metric-header">
              <span>Recovery Time (ms)</span>
              <Timer size={16} className="metric-icon" />
            </div>
            <div className="metric-value">{status.recovery_time_ms} ms</div>
            <div className="metric-sub">
              {status.last_recovery_time
                ? `Last restored: ${status.last_recovery_time}`
                : 'Awaiting recovery run'}
            </div>
          </div>
        </section>

        {/* RPO / Data Loss Explanation */}
        <section className="rpo-note">
          <Info size={20} color="#2563eb" style={{ flexShrink: 0, marginTop: 2 }} />
          <div>
            <strong>Recovery Point Objective (RPO) Notice:</strong> Backups
            capture a snapshot of primary storage at the exact time{' '}
            <em>Create Backup</em> is clicked. Any records added{' '}
            <strong>after the latest backup</strong> are not present in backup
            storage and may not be recovered if primary storage fails.
          </div>
        </section>

        {/* Disaster Recovery Controls */}
        <section className="card">
          <h2 className="card-title">
            <ShieldCheck size={20} color="#2563eb" />
            Disaster Recovery Operations
          </h2>
          <div className="controls-row">
            <button
              type="button"
              className="btn btn-blue"
              onClick={handleCreateBackup}
              disabled={loading || isPrimaryFailed}
            >
              <Archive size={17} />
              Create Backup
            </button>

            <button
              type="button"
              className="btn btn-danger"
              onClick={handleSimulateFailure}
              disabled={loading || isPrimaryFailed}
            >
              <ServerCrash size={17} />
              Simulate Failure
            </button>

            <button
              type="button"
              className="btn btn-success"
              onClick={handleRestoreBackup}
              disabled={loading || !hasBackup}
            >
              <RotateCcw size={17} />
              Restore Backup
            </button>

            <button
              type="button"
              className="btn btn-outline"
              onClick={handleResetDemo}
              disabled={loading}
            >
              <RefreshCw size={16} />
              Reset Demo
            </button>
          </div>

          <div className="flow-strip" aria-label="Disaster Recovery Lifecycle">
            <span className="flow-step">1. Data Creation</span> →
            <span className="flow-step">2. Primary Storage</span> →
            <span className="flow-step">3. Backup Creation</span> →
            <span className="flow-step">4. Simulated Failure</span> →
            <span className="flow-step">5. Backup Restoration</span> →
            <span className="flow-step">6. Recovered Data</span>
          </div>
        </section>

        {/* Form + Customer Records Table */}
        <section className="workspace-grid">
          {/* Add Customer Record Form */}
          <div className="card">
            <h2 className="card-title">
              <PlusCircle size={20} color="#2563eb" />
              Add Customer Record
            </h2>

            {isPrimaryFailed && (
              <div className="form-warning">
                <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
                <span>
                  Primary storage is <strong>FAILED</strong>. Normal write
                  operations are disabled until you restore a backup.
                </span>
              </div>
            )}

            <form onSubmit={handleAddRecord}>
              <div className="form-group">
                <label htmlFor="customer_id">Customer ID</label>
                <input
                  id="customer_id"
                  name="customer_id"
                  type="text"
                  placeholder="e.g. CUST-101"
                  value={form.customer_id}
                  onChange={handleInputChange}
                  disabled={isPrimaryFailed || loading}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="customer_name">Customer Name</label>
                <input
                  id="customer_name"
                  name="customer_name"
                  type="text"
                  placeholder="e.g. Aarav Sharma"
                  value={form.customer_name}
                  onChange={handleInputChange}
                  disabled={isPrimaryFailed || loading}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="product">Product</label>
                <input
                  id="product"
                  name="product"
                  type="text"
                  placeholder="e.g. Cloud Compute Plan"
                  value={form.product}
                  onChange={handleInputChange}
                  disabled={isPrimaryFailed || loading}
                  required
                />
              </div>

              <div className="form-group">
                <label htmlFor="email">Email</label>
                <input
                  id="email"
                  name="email"
                  type="email"
                  placeholder="e.g. aarav@example.com"
                  value={form.email}
                  onChange={handleInputChange}
                  disabled={isPrimaryFailed || loading}
                  required
                />
              </div>

              <button
                type="submit"
                className="btn btn-primary full-width"
                disabled={isPrimaryFailed || loading}
              >
                <PlusCircle size={17} />
                Add Record
              </button>
            </form>

            {isPrimaryFailed && (
              <button
                type="button"
                className="btn btn-outline full-width mt-10"
                onClick={handleTestRejectedWrite}
                disabled={loading}
              >
                <ShieldAlert size={16} />
                Test Rejected Write (API Check)
              </button>
            )}
          </div>

          {/* Stored Customer Records Table */}
          <div className="card">
            <div className="table-header-row">
              <h2 className="card-title" style={{ marginBottom: 0 }}>
                <Database size={20} color="#2563eb" />
                Primary Storage Records
              </h2>
              <span className="record-count-pill">
                {records.length} Record{records.length === 1 ? '' : 's'}
              </span>
            </div>

            {isPrimaryFailed ? (
              <div className="empty-state failed-box">
                <ServerCrash size={36} style={{ marginBottom: 10 }} />
                <h3>Primary Storage Unavailable (FAILED)</h3>
                <p style={{ marginTop: 6 }}>
                  Primary storage has failed in this safe simulation. Your backup
                  data remains safely preserved in backup storage. Click{' '}
                  <strong>Restore Backup</strong> above to recover.
                </p>
              </div>
            ) : records.length === 0 ? (
              <div className="empty-state">
                <Database size={32} style={{ marginBottom: 8, color: '#3b82f6' }} />
                <p>No customer records found in primary storage.</p>
                <p style={{ fontSize: '0.84rem', marginTop: 4 }}>
                  Use the form on the left to add synthetic customer records.
                </p>
              </div>
            ) : (
              <div className="table-wrapper">
                <table>
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Customer ID</th>
                      <th>Customer Name</th>
                      <th>Product</th>
                      <th>Email</th>
                      <th>Created At</th>
                    </tr>
                  </thead>
                  <tbody>
                    {records.map((rec, index) => (
                      <tr key={rec.customer_id}>
                        <td>{index + 1}</td>
                        <td>
                          <strong>{rec.customer_id}</strong>
                        </td>
                        <td>{rec.customer_name}</td>
                        <td>{rec.product}</td>
                        <td>{rec.email}</td>
                        <td>{rec.created_at}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </section>
      </main>

      <footer className="footer">
        Cloud Disaster Recovery Dashboard — Academic Simulation Activity (No paid
        AWS resources used)
      </footer>
    </div>
  );
}
