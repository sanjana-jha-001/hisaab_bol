import { messageFromResponse } from './errors.js';

const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
  });
  if (!response.ok) {
    let body = null;
    try { body = await response.json(); } catch { body = null; }
    throw new Error(messageFromResponse(response.status, body));
  }
  if (response.status === 204) return null;
  return response.json();
}

export const api = {
  extract: (text) => request('/api/extract', { method: 'POST', body: JSON.stringify({ text }) }),
  create: (data) => request('/api/transactions', { method: 'POST', body: JSON.stringify(data) }),
  transactions: () => request('/api/transactions'),
  employers: () => request('/api/employers'),
  weekly: () => request('/api/summary/weekly'),
};
