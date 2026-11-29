// Turns a failed API response body into a readable message for the user.
// FastAPI sends { detail: "text" } for simple errors and { detail: [{msg}, ...] } for validation errors.
export function messageFromResponse(status, body) {
  const fallback = `Request failed (${status})`;
  if (!body || typeof body !== 'object') return fallback;
  if (Array.isArray(body.detail)) {
    const messages = body.detail.map(d => (d && d.msg) ? d.msg : null).filter(Boolean);
    return messages.length ? messages.join('; ') : fallback;
  }
  if (typeof body.detail === 'string' && body.detail.trim()) return body.detail;
  return fallback;
}
