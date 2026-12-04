import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { App } from '../App.jsx';
import * as api from '../services/api.js';

vi.mock('../services/api.js', () => ({
  extractApiError: (e) => e?.message || 'Error',
  fetchHealth: vi.fn(),
  fetchDocuments: vi.fn(),
  fetchObligations: vi.fn(),
  fetchConflicts: vi.fn(),
  fetchReports: vi.fn(),
  fetchAmendmentsHistory: vi.fn(),
  fetchAgentsStatus: vi.fn(),
  seedDemoCorpus: vi.fn(),
  uploadDocument: vi.fn(),
  runAnalysis: vi.fn(),
  fetchAnalysisJob: vi.fn(),
  injectAmendment: vi.fn(),
}));

describe('LexGuard AI Frontend Application', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.fetchHealth.mockResolvedValue({
      status: 'ok',
      architecture: 'custom-python-orchestrator',
      adkUsed: false,
      cloudRunRequired: false,
      supabaseUsed: false,
      databaseMode: 'sqlite_local',
      geminiConfigured: true,
      geminiModel: 'gemini-3.5-flash-lite',
    });
    api.fetchDocuments.mockResolvedValue([
      {
        id: 'doc-1',
        title: '[FICTIONAL DEMO] ADSEA-2026',
        regulation_code: 'ADSEA-2026',
        jurisdiction: 'Aethelgard',
        version: 1,
        is_simulated: false,
        is_fictional_demo: true,
        page_count: 2,
        chunk_count: 1,
        chunks: [
          {
            id: 'ch-1',
            section_number: 'Section 12(a)',
            section_title: 'Erasure',
            page_number: 1,
            content: 'Controllers must erase personal identifiers within 72 hours.',
          },
        ],
      },
    ]);
    api.fetchObligations.mockResolvedValue([
      {
        id: 'ob-1',
        regulation_name: 'ADSEA-2026',
        section_number: 'Section 12(a)',
        page_number: 1,
        exact_quotation: 'Controllers must erase personal identifiers within 72 hours.',
        summary: 'Erase personal data in 72h',
        verification_status: 'VERIFIED',
      },
    ]);
    api.fetchConflicts.mockResolvedValue([
      {
        conflict_id: 'CONF-001',
        regulation_a: 'ADSEA-2026',
        section_a: 'Section 12(a)',
        quotation_a: 'erase within 72 hours',
        regulation_b: 'VFARM-2025',
        section_b: 'Section 4(1)',
        quotation_b: 'immutable 7-year ledger',
        obligation_a: 'Erasure 72h',
        obligation_b: 'Retention 7y',
        classification: 'direct_conflict',
        explanation: 'Direct PII retention vs deletion conflict.',
        technical_workaround: 'Use KMS key shredding.',
        evidence_verification_status: 'VERIFIED',
      },
    ]);
    api.fetchReports.mockResolvedValue([
      {
        id: 'rep-1',
        version: 1,
        system_name: 'Demo System',
        verified_obligations: [
          {
            id: 'ob-1',
            regulation_name: 'ADSEA-2026',
            section_number: 'Section 12(a)',
            page_number: 1,
            exact_quotation: 'erase within 72h',
            summary: 'Erase in 72h',
          },
        ],
        unverified_obligations: [],
        verified_claims_count: 1,
        unverified_claims_count: 0,
        architecture: { approval_status: 'BLOCKED' },
        executive_summary: 'Report v1 generated.',
        disclaimer: 'COMPLIANCE-ENGINEERING DRAFT ONLY — NOT FORMAL LEGAL COUNSEL.',
        created_at: '2026-12-04T00:00:00Z',
      },
    ]);
    api.fetchAmendmentsHistory.mockResolvedValue([]);
    api.fetchAgentsStatus.mockResolvedValue({
      agents: [
        {
          agent_name: 'Retrieval Agent',
          module_path: 'backend/agents/retrieval_agent.py',
          role: 'BM25 + pgvector',
          status: 'completed',
          last_duration_ms: 42,
          last_output_summary: 'Retrieved 6 chunks',
        },
      ],
      latestBlueprint: {
        version: 1,
        approval_status: 'BLOCKED',
        system_summary: 'Blocked due to immutable PII.',
        blocked_reasons: ['Right to erasure weakened'],
        rights_checks: [
          {
            rule_id: 'RIGHT_TO_ERASURE',
            component_name: 'Audit DB',
            passed: false,
            statutory_reference: 'ADSEA-2026 Section 12(a)',
            explanation: 'Immutable PII blocks erasure.',
          },
        ],
        components: [],
      },
      recentJobs: [],
    });
  });

  it('renders live dashboard metrics, disclaimer, and navigates all 9 pages', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Compliance Engineering Dashboard')).toBeInTheDocument();
    });

    expect(
      screen.getByText(/compliance-engineering drafts, not formal legal counsel/i),
    ).toBeInTheDocument();
    expect(screen.getByText('BLOCKED')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Conflict Matrix' }));
    expect(screen.getByText('CONF-001')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Architecture Designer' }));
    expect(screen.getByText(/Mandatory Rights Gate: BLOCKED/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Legal Corpus' }));
    expect(screen.getByText('FICTIONAL DEMO CORPUS')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'AI Agents' }));
    expect(screen.getByText('Independent Multi-Agent Engine')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'New Analysis' }));
    expect(screen.getByText('New Multi-Agent Compliance Analysis')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Amendment Simulator' }));
    expect(screen.getByText('Simulated Regulatory Amendment Engine')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Compliance Reports' }));
    expect(screen.getByText(/Report v1 — Demo System/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Settings' }));
    expect(screen.getByText('custom-python-orchestrator')).toBeInTheDocument();
  });
});
