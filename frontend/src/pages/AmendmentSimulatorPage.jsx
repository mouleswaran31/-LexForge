import { useEffect, useState } from 'react';
import { GitCompare, Loader2 } from 'lucide-react';
import { extractApiError, injectAmendment } from '../services/api.js';

export function AmendmentSimulatorPage({ documents, amendments, onRefresh }) {
  const baseDocs = documents.filter((d) => !d.is_simulated);
  const [baseDocId, setBaseDocId] = useState('');
  const [sectionNumber, setSectionNumber] = useState('Section 12(a)');
  const [previousWording, setPreviousWording] = useState(
    'Every data controller shall permanently erase all personal identifiers and linked behavioral telemetry within 72 hours of receiving a verified erasure request from a data subject, without retaining shadow copies.',
  );
  const [newWording, setNewWording] = useState(
    'Every data controller shall erase all personal identifiers within 24 hours of receiving a verified erasure request and publish cryptographic erasure proof receipts to the subject.',
  );
  const [submitting, setSubmitting] = useState(false);
  const [latestImpact, setLatestImpact] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!baseDocId && baseDocs.length > 0) {
      setBaseDocId(baseDocs[0].id);
    }
  }, [baseDocs, baseDocId]);

  const handleSimulate = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const impact = await injectAmendment({
        base_document_id: baseDocId,
        section_number: sectionNumber,
        previous_wording: previousWording,
        new_wording: newWording,
        rerun_assessment: true,
      });
      setLatestImpact(impact);
      await onRefresh();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-50">Simulated Regulatory Amendment Engine</h1>
        <p className="mt-1 text-xs text-slate-400">
          Preserves the original corpus untouched, labels simulated wording changes clearly, re-runs affected assessments, and creates a new report version.
        </p>
      </div>

      <form onSubmit={handleSimulate} className="space-y-4 rounded-xl border border-slate-800 bg-[#0D1529] p-5 text-xs">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label htmlFor="base-doc" className="block font-medium text-slate-300">
              Original Statutory Document (Preserved Immutable)
            </label>
            <select
              id="base-doc"
              value={baseDocId}
              onChange={(e) => setBaseDocId(e.target.value)}
              required
              className="mt-1 w-full rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-slate-100"
            >
              {baseDocs.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.regulation_code} — {d.title}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="amend-sec" className="block font-medium text-slate-300">
              Target Section Number
            </label>
            <input
              id="amend-sec"
              type="text"
              required
              value={sectionNumber}
              onChange={(e) => setSectionNumber(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-slate-100"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div>
            <label htmlFor="prev-wording" className="block font-medium text-slate-300">
              Previous Statutory Wording
            </label>
            <textarea
              id="prev-wording"
              rows={4}
              required
              value={previousWording}
              onChange={(e) => setPreviousWording(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-700 bg-[#070B19] p-3 text-slate-200"
            />
          </div>

          <div>
            <label htmlFor="new-wording" className="block font-medium text-amber-300">
              Simulated Amended Wording
            </label>
            <textarea
              id="new-wording"
              rows={4}
              required
              value={newWording}
              onChange={(e) => setNewWording(e.target.value)}
              className="mt-1 w-full rounded-lg border border-amber-500/40 bg-[#070B19] p-3 text-slate-100"
            />
          </div>
        </div>

        {error && (
          <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-rose-200">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={submitting || !baseDocId}
          className="inline-flex items-center gap-2 rounded-lg border border-amber-400/50 bg-amber-500/20 px-4 py-2 font-semibold text-amber-100 hover:bg-amber-500/30 disabled:opacity-50"
        >
          {submitting ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> : <GitCompare className="h-4 w-4" aria-hidden="true" />}
          <span>{submitting ? 'Simulating Amendment...' : 'Inject Simulated Amendment & Re-Assess'}</span>
        </button>
      </form>

      {(latestImpact ? [latestImpact] : []).concat(amendments.filter((a) => a.id !== latestImpact?.id)).map((item) => (
        <article key={item.id} className="rounded-xl border border-amber-500/30 bg-[#0D1529] p-4 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="font-semibold text-amber-200">
              [SIMULATED AMENDMENT] {item.regulation_code} · {item.section_number}
            </div>
            <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-emerald-300">
              Report v{item.report_version}
            </span>
          </div>
          <p className="mt-2 text-slate-200">{item.diff_summary}</p>
          <div className="mt-3 grid grid-cols-1 gap-2 md:grid-cols-3">
            <div className="rounded border border-slate-800 bg-[#070B19] p-2.5">
              <div className="font-semibold text-sky-300">New Obligations</div>
              <ul className="mt-1 list-disc pl-4 text-slate-300">
                {(item.new_obligations || []).map((x, idx) => <li key={idx}>{x}</li>)}
              </ul>
            </div>
            <div className="rounded border border-slate-800 bg-[#070B19] p-2.5">
              <div className="font-semibold text-rose-300">Affected Conflicts</div>
              <ul className="mt-1 list-disc pl-4 text-slate-300">
                {(item.affected_conflicts || []).map((x, idx) => <li key={idx}>{x}</li>)}
              </ul>
            </div>
            <div className="rounded border border-slate-800 bg-[#070B19] p-2.5">
              <div className="font-semibold text-amber-300">Affected Components</div>
              <ul className="mt-1 list-disc pl-4 text-slate-300">
                {(item.affected_architecture_components || []).map((x, idx) => <li key={idx}>{x}</li>)}
              </ul>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}
