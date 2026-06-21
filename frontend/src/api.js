/**
 * API client for the CA Notice Assistant backend.
 * All calls go to the FastAPI server at /api/notices.
 */

const BASE = '/api/notices';

/**
 * Upload a PDF notice file.
 * @param {File} file
 * @returns {Promise<Object>} UploadResponse
 */
export async function uploadNotice(file) {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${BASE}/upload`, { method: 'POST', body: form });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Upload failed (${res.status})`);
  }
  return res.json();
}

/**
 * Analyse a previously uploaded notice.
 * @param {string} id Notice ID
 * @returns {Promise<Object>} AnalyseResponse
 */
export async function analyseNotice(id) {
  const res = await fetch(`${BASE}/${id}/analyse`, { method: 'POST' });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Analysis failed (${res.status})`);
  }
  return res.json();
}

/**
 * Generate a draft response for an analysed notice.
 * @param {string} id Notice ID
 * @returns {Promise<Object>} DraftResponseSchema
 */
export async function draftResponse(id) {
  const res = await fetch(`${BASE}/${id}/draft`, { method: 'POST' });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Draft generation failed (${res.status})`);
  }
  return res.json();
}

/**
 * List all notices.
 * @returns {Promise<Array>} list of NoticeListItem
 */
export async function listNotices() {
  const res = await fetch(`${BASE}/`);
  if (!res.ok) throw new Error('Failed to list notices');
  return res.json();
}

/**
 * Get full notice details.
 * @param {string} id
 * @returns {Promise<Object>} Notice
 */
export async function getNotice(id) {
  const res = await fetch(`${BASE}/${id}`);
  if (!res.ok) throw new Error('Notice not found');
  return res.json();
}

/**
 * Update notice status (review/approve workflow).
 * @param {string} id
 * @param {string} status
 * @returns {Promise<Object>} Notice
 */
export async function updateStatus(id, status) {
  const res = await fetch(`${BASE}/${id}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Status update failed');
  }
  return res.json();
}

/**
 * Delete a notice.
 * @param {string} id
 */
export async function deleteNotice(id) {
  const res = await fetch(`${BASE}/${id}`, { method: 'DELETE' });
  if (!res.ok) throw new Error('Delete failed');
}

/**
 * Check backend health.
 * @returns {Promise<Object>} HealthCheck
 */
export async function checkHealth() {
  const res = await fetch('/health');
  if (!res.ok) throw new Error('Health check failed');
  return res.json();
}
