const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || `Request failed with status ${response.status}`);
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}

export const api = {
  getRecords: () => request('/records'),
  addRecord: (record) =>
    request('/records', {
      method: 'POST',
      body: JSON.stringify(record),
    }),
  createBackup: () =>
    request('/backup', {
      method: 'POST',
    }),
  simulateFailure: () =>
    request('/failure', {
      method: 'POST',
    }),
  restoreBackup: () =>
    request('/restore', {
      method: 'POST',
    }),
  getStatus: () => request('/status'),
  resetDemo: () =>
    request('/reset', {
      method: 'POST',
    }),
};
