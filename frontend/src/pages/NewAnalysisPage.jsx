import { useEffect, useState } from 'react';
import { Loader2, Play, Plus, ShieldAlert, Trash2 } from 'lucide-react';
import { extractApiError, fetchAnalysisJob, runAnalysis } from '../services/api.js';

const DEFAULT_CONTROL = {
  component_name: 'Erasure & Key-Shredding Vault',
  control_description: 'Cryptographic erasure keys deleted within 72h alongside tokenized audit ledger.',
  retention_days: 2555,
  supports_erasure: true,
  breach_notification_hours: 24,
  explicit_consent_required: true,
  allow_prechecked_consent: false,
  immutable_append_only_pii: false,
};

export function NewAnalysisPage({ documents, onAnalysisCompleted, onNavigate }) {
  const [systemName, setSystemName] = useState('LexGuard Target Fintech Platform');
  const [query, setQuery] = useState(
    'Identify data erasure, breach notification, consent, and retention conflicts across selected statutes.',
  );
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [controls, setControls] = useState([DEFAULT_CONTROL]);
  const [asyncMode, setAsyncMode] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [jobState, setJobState] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (selectedDocIds.length === 0 && documents.length > 0) {
      setSelectedDocIds(documents.filter((d) => !d.is_simulated).map((d) => d.id));
    }
  }, [documents, selectedDocIds.length]);

  useEffect(() => {
    if (!jobState || jobState.status === 'completed' || jobState.status === 'failed') {
      return undefined;
    }
    const timer = setInterval(async () => {
      try {
        const res = await fetchAnalysisJob(jobState.id);
        setJobState(res.job);
        if (res.job.status === 'completed') {
          await onAnalysisCompleted();
        }
      } catch {
        // Keep polling cleanly on transient glitch
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [jobState, onAnalysisCompleted]);

  const toggleDoc = (id) => {
    setSelectedDocIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const updateControl = (index, field, value) => {
    setControls((prev) =>
      prev.map((ctrl, idx) => (idx === index ? { ...ctrl, [field]: value } : ctrl)),
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const result = await runAnalysis({
        system_name: systemName,
        query,
        document_ids: selectedDocIds,
        proposed_controls: controls,
        async_mode: asyncMode,
      });
      setJobState(result.job);
      if (result.job.status === 'completed') {
        await onAnalysisCompleted();
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-50">New Multi-Agent Compliance Analysis</h1>
        <p className="mt-1 text-xs text-slate-400">
          Executes the 6-agent Python orchestrator with deterministic verbatim citation verification and mandatory rights guardrails.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5 rounded-xl border border-slate-800 bg-[#0D1529] p-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label htmlFor="sys-name" className="block text-xs font-medium text-slate-300">
              Target System Name
            </label>
            <input
              id="sys-name"
              type="text"
              required
              value={systemName}
              onChange={(e) => setSystemName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
            />
          </div>

          <div className="flex items-end">
            <label className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#070B19] px-3 py-2 text-xs text-slate-200">
              <input
                type="checkbox"
                checked={asyncMode}
                onChange={(e) => setAsyncMode(e.target.checked)}
                className="accent-amber-400"
              />
              <span>Queue background job (`async_mode=true`, local worker only — keep unchecked on Vercel single deployment)</span>
            </label>
          </div>
        </div>

        <div>
          <label htmlFor="analysis-query" className="block text-xs font-medium text-slate-300">
            Regulatory Assessment Scope / Query
          </label>
          <textarea
            id="analysis-query"
            rows={2}
            required
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-xs text-slate-100 focus:border-amber-400 focus:outline-none"
          />
        </div>

        <div>
          <div className="text-xs font-medium text-slate-300">
            Select Statutory Documents ({selectedDocIds.length} selected)
          </div>
          {documents.length === 0 ? (
            <div className="mt-2 rounded-lg border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
              No corpus documents loaded yet. Visit Legal Corpus or click Load Fictional Demo Corpus on the Dashboard.
            </div>
          ) : (
            <div className="mt-2 grid grid-cols-1 gap-2 md:grid-cols-2">
              {documents.map((doc) => (
                <label
                  key={doc.id}
                  className="flex cursor-pointer items-center gap-2 rounded-lg border border-slate-800 bg-[#070B19] p-2.5 text-xs"
                >
                  <input
                    type="checkbox"
                    checked={selectedDocIds.includes(doc.id)}
                    onChange={() => toggleDoc(doc.id)}
                    className="accent-amber-400"
                  />
                  <span className="truncate font-medium text-slate-100">{doc.title}</span>
                  <span className="ml-auto rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                    {doc.regulation_code}
                  </span>
                </label>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-3 border-t border-slate-800 pt-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-300">
              Proposed System Controls (Tested by Mandatory Rights Guard)
            </h2>
            <button
              type="button"
              onClick={() => setControls((prev) => [...prev, { ...DEFAULT_CONTROL, component_name: `Control ${prev.length + 1}` }])}
              className="inline-flex items-center gap-1 rounded border border-slate-700 bg-[#070B19] px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-800"
            >
              <Plus className="h-3 w-3" aria-hidden="true" />
              <span>Add Control</span>
            </button>
          </div>

          {controls.map((ctrl, idx) => (
            <div key={idx} className="space-y-3 rounded-lg border border-slate-800 bg-[#070B19] p-3 text-xs">
              <div className="flex items-center justify-between gap-2">
                <input
                  type="text"
                  aria-label="Component Name"
                  value={ctrl.component_name}
                  onChange={(e) => updateControl(idx, 'component_name', e.target.value)}
                  className="flex-1 rounded border border-slate-700 bg-[#0D1529] px-2.5 py-1.5 text-slate-100"
                />
                {controls.length > 1 && (
                  <button
                    type="button"
                    aria-label="Remove control"
                    onClick={() => setControls((prev) => prev.filter((_, i) => i !== idx))}
                    className="rounded border border-rose-500/30 p-1.5 text-rose-300 hover:bg-rose-500/10"
                  >
                    <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                  </button>
                )}
              </div>

              <input
                type="text"
                aria-label="Control Description"
                value={ctrl.control_description}
                onChange={(e) => updateControl(idx, 'control_description', e.target.value)}
                className="w-full rounded border border-slate-700 bg-[#0D1529] px-2.5 py-1.5 text-slate-100"
              />

              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                  <input
                    type="checkbox"
                    checked={ctrl.supports_erasure}
                    onChange={(e) => updateControl(idx, 'supports_erasure', e.target.checked)}
                    className="accent-emerald-400"
                  />
                  <span>Supports Erasure</span>
                </label>
                <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                  <input
                    type="checkbox"
                    checked={ctrl.immutable_append_only_pii}
                    onChange={(e) => updateControl(idx, 'immutable_append_only_pii', e.target.checked)}
                    className="accent-rose-400"
                  />
                  <span>Immutable PII Log</span>
                </label>
                <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                  <input
                    type="checkbox"
                    checked={ctrl.explicit_consent_required}
                    onChange={(e) => updateControl(idx, 'explicit_consent_required', e.target.checked)}
                    className="accent-emerald-400"
                  />
                  <span>Explicit Consent</span>
                </label>
                <div className="flex items-center gap-1.5 text-[11px] text-slate-300">
                  <span>Breach SLA (h):</span>
                  <input
                    type="number"
                    min={1}
                    max={720}
                    value={ctrl.breach_notification_hours}
                    onChange={(e) => updateControl(idx, 'breach_notification_hours', Number(e.target.value) || 24)}
                    className="w-16 rounded border border-slate-700 bg-[#0D1529] px-1.5 py-0.5 text-slate-100"
                  />
                </div>
              </div>
            </div>
          ))}
        </div>

        {error && (
          <div role="alert" className="flex items-start gap-2 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
            <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" aria-hidden="true" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex items-center gap-2 rounded-lg border border-amber-400/50 bg-amber-500/20 px-4 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/30 disabled:opacity-50"
        >
          {submitting ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <Play className="h-4 w-4" aria-hidden="true" />}
          <span>{submitting ? 'Running Orchestrator...' : 'Execute 6-Agent Compliance Analysis'}</span>
        </button>
      </form>

      {jobState && (
        <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-semibold text-slate-100">Job {jobState.id}</span>
              <span className="ml-2 rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] uppercase text-sky-300">
                {jobState.status} ({jobState.progress_pct}%)
              </span>
            </div>
            {jobState.report_id && (
              <button
                type="button"
                onClick={() => onNavigate('reports')}
                className="rounded border border-emerald-400/40 bg-emerald-500/15 px-3 py-1 font-semibold text-emerald-200 hover:bg-emerald-500/25"
              >
                View Report
              </button>
            )}
          </div>
          <div className="mt-3 space-y-1.5">
            {(jobState.agent_logs || []).map((log, i) => (
              <div key={i} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-[#070B19] px-3 py-2">
                <span className="font-semibold text-slate-100">
                  {log.step_order}. {log.agent_name}
                </span>
                <span className="text-slate-300">{log.output_summary}</span>
                <span className="font-mono text-[11px] text-slate-400">{log.duration_ms} ms</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
