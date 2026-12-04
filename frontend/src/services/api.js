import axios from 'axios';

const baseURL = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');

export const apiClient = axios.create({
  baseURL: baseURL || '',
  timeout: 60000,
  headers: {
    Accept: 'application/json',
  },
});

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
  return data;
}

export async function fetchDocuments() {
  const { data } = await apiClient.get('/api/documents');
  return data.data || [];
}

export async function seedDemoCorpus() {
  const { data } = await apiClient.post('/api/documents/demo-seed');
  return data.data;
}

export async function uploadDocument(formData) {
  const { data } = await apiClient.post('/api/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data.data;
}

export async function runAnalysis(payload) {
  const { data } = await apiClient.post('/api/analysis/run', payload);
  return data.data;
}

export async function fetchAnalysisJob(jobId) {
  const { data } = await apiClient.get(`/api/analysis/${encodeURIComponent(jobId)}`);
  return data.data;
}

export async function fetchObligations(params = {}) {
  const { data } = await apiClient.get('/api/obligations', { params });
  return data.data || [];
}

export async function fetchConflicts(params = {}) {
  const { data } = await apiClient.get('/api/conflicts', { params });
  return data.data || [];
}

export async function injectAmendment(payload) {
  const { data } = await apiClient.post('/api/amendments/inject', payload);
  return data.data;
}

export async function fetchAmendmentsHistory() {
  const { data } = await apiClient.get('/api/amendments/history');
  return data.data || [];
}

export async function fetchReports() {
  const { data } = await apiClient.get('/api/reports');
  return data.data || [];
}

export async function fetchReportById(reportId) {
  const { data } = await apiClient.get(`/api/reports/${encodeURIComponent(reportId)}`);
  return data.data;
}

export async function fetchAgentsStatus() {
  const { data } = await apiClient.get('/api/agents/status');
  return data.data;
}
