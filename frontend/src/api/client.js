import axios from 'axios';

const api = axios.create({
  baseURL: 'http://localhost:8000',
  headers: { 'Content-Type': 'application/json' }
});

// ─── Ingest ──────────────────────────────────────────────────────
export const ingestRepo = (data) => api.post("/api/ingest", data);
export const getIngestStatus = (repoId) => api.get(`/api/ingest/status/${repoId}`);

// ─── Query ───────────────────────────────────────────────────────
export const queryRepo = (data) => api.post("/api/query", data);

// ─── Repos ───────────────────────────────────────────────────────
export const listRepos = () => api.get("/api/repos");
export const deleteRepo = (repoId) => api.delete(`/api/repos/${repoId}`);

export default api;
