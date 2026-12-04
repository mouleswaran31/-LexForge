import axios from 'axios';

const baseURL = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');

export const apiClient = axios.create({
  baseURL: baseURL || '',
  timeout: 60000,
  headers: {
    Accept: 'application/json',
  },
});

function assertJsonPayload(payload) {
  if (typeof payload === 'string' || !payload || typeof payload !== 'object') {
    throw new Error(
      'Backend API is not connected to this frontend deployment. Run the FastAPI backend locally or set VITE_API_BASE_URL.',
    );
  }
  return payload;
}

export function extractApiError(error) {
  if (error?.response?.data?.error?.message) {
    return error.response.data.error.message;
  }
  if (error?.response?.data?.detail) {
    return typeof error.response.data.detail === 'string'
      ? error.response.data.detail
      : JSON.stringify(error.response.data.detail);
  }
  return error?.message || 'Unexpected API communication failure.';
}

export async function fetchHealth() {
  const { data } = await apiClient.get('/health');
  return assertJsonPayload(data);
}

export async function fetchDocuments() {
  const { data } = await apiClient.get('/api/documents');
  const parsed = assertJsonPayload(data);
  return Array.isArray(parsed.data) ? parsed.data : [];
}

export async function seedDemoCorpus() {
  const { data } = await apiClient.post('/api/documents/demo-seed');
  return assertJsonPayload(data).data;
}

export async function uploadDocument(formData) {
  const { data } = await apiClient.post('/api/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return assertJsonPayload(data).data;
}

export async function runAnalysis(payload) {
  const { data } = await apiClient.post('/api/analysis/run', payload);
  return assertJsonPayload(data).data;
}

export async function fetchAnalysisJob(jobId) {
  const { data } = await apiClient.get(`/api/analysis/${encodeURIComponent(jobId)}`);
  return assertJsonPayload(data).data;
}

export async function fetchObligations(params = {}) {
  const { data } = await apiClient.get('/api/obligations', { params });
  const parsed = assertJsonPayload(data);
  return Array.isArray(parsed.data) ? parsed.data : [];
}

export async function fetchConflicts(params = {}) {
  const { data } = await apiClient.get('/api/conflicts', { params });
  const parsed = assertJsonPayload(data);
  return Array.isArray(parsed.data) ? parsed.data : [];
}

export async function injectAmendment(payload) {
  const { data } = await apiClient.post('/api/amendments/inject', payload);
  return assertJsonPayload(data).data;
}

export async function fetchAmendmentsHistory() {
  const { data } = await apiClient.get('/api/amendments/history');
  const parsed = assertJsonPayload(data);
  return Array.isArray(parsed.data) ? parsed.data : [];
}

export async function fetchReports() {
  const { data } = await apiClient.get('/api/reports');
  const parsed = assertJsonPayload(data);
  return Array.isArray(parsed.data) ? parsed.data : [];
}

export async function fetchReportById(reportId) {
  const { data } = await apiClient.get(`/api/reports/${encodeURIComponent(reportId)}`);
  return assertJsonPayload(data).data;
}

export async function fetchAgentsStatus() {
  const { data } = await apiClient.get('/api/agents/status');
  return assertJsonPayload(data).data;
}
