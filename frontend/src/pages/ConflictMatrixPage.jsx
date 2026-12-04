import { useState } from 'react';
import { ShieldAlert } from 'lucide-react';

export function ConflictMatrixPage({ conflicts }) {
  const [classFilter, setClassFilter] = useState('all');
  const [statusFilter, setStatusFilter] = useState('all');

  const filtered = conflicts.filter((c) => {
    if (classFilter !== 'all' && c.classification !== classFilter) return false;
    if (statusFilter !== 'all' && c.evidence_verification_status !== statusFilter) return false;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Regulatory Conflict Matrix</h1>
          <p className="mt-1 text-xs text-slate-400">
            Distinguishes direct legal conflicts from apparent conflicts and technical implementation difficulties, grounded to exact statutory quotes.
          </p>
        </div>

        <div className="flex flex-wrap gap-2 text-xs">
          <select
            aria-label="Filter by classification"
            value={classFilter}
            onChange={(e) => setClassFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-1.5 text-slate-200"
          >
            <option value="all">All Classifications</option>
            <option value="direct_conflict">Direct Conflict</option>
            <option value="apparent_conflict">Apparent Conflict</option>
            <option value="implementation_difficulty">Implementation Difficulty</option>
          </select>

          <select
            aria-label="Filter by verification status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-1.5 text-slate-200"
          >
            <option value="all">All Verification States</option>
            <option value="VERIFIED">VERIFIED</option>
            <option value="UNVERIFIED">UNVERIFIED</option>
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-6 text-xs text-slate-400">
          No conflicts match the active filters. Run an analysis in New Analysis to populate the matrix.
        </div>
      ) : (
        <div className="space-y-4">
          {filtered.map((conflict) => (
            <article key={conflict.conflict_id} className="rounded-xl border border-slate-800 bg-[#0D1529] p-4 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="h-4 w-4 text-amber-300" aria-hidden="true" />
                  <span className="font-mono font-bold text-slate-100">{conflict.conflict_id}</span>
                  <span
                    className={`rounded border px-2 py-0.5 font-mono text-[10px] uppercase ${
                      conflict.classification === 'direct_conflict'
                        ? 'border-rose-400/50 bg-rose-500/20 text-rose-200'
                        : conflict.classification === 'apparent_conflict'
                          ? 'border-amber-400/50 bg-amber-500/20 text-amber-200'
                          : 'border-sky-400/50 bg-sky-500/20 text-sky-200'
                    }`}
                  >
                    {conflict.classification.replace(/_/g, ' ')}
                  </span>
                </div>

                <span
                  className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${
                    conflict.evidence_verification_status === 'VERIFIED'
                      ? 'border-emerald-400/50 bg-emerald-500/15 text-emerald-200'
                      : 'border-rose-400/50 bg-rose-500/15 text-rose-200'
                  }`}
                >
                  {conflict.evidence_verification_status}
                </span>
              </div>

              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                <div className="rounded-lg border border-slate-800 bg-[#070B19] p-3">
                  <div className="font-semibold text-sky-300">
                    Regulation A: {conflict.regulation_a} ({conflict.section_a})
                  </div>
                  <div className="mt-1 text-slate-200">{conflict.obligation_a}</div>
                  <blockquote className="mt-2 border-l-2 border-sky-400/50 pl-2.5 italic text-slate-300">
                    &ldquo;{conflict.quotation_a}&rdquo;
                  </blockquote>
                </div>

                <div className="rounded-lg border border-slate-800 bg-[#070B19] p-3">
                  <div className="font-semibold text-amber-300">
                    Regulation B: {conflict.regulation_b} ({conflict.section_b})
                  </div>
                  <div className="mt-1 text-slate-200">{conflict.obligation_b}</div>
                  <blockquote className="mt-2 border-l-2 border-amber-400/50 pl-2.5 italic text-slate-300">
                    &ldquo;{conflict.quotation_b}&rdquo;
                  </blockquote>
                </div>
              </div>

              <div className="mt-3 space-y-1.5 text-slate-300">
                <div>
                  <strong className="text-slate-100">Explanation:</strong> {conflict.explanation}
                </div>
                {conflict.applicability_conditions && (
                  <div>
                    <strong className="text-slate-100">Applicability Conditions:</strong>{' '}
                    {conflict.applicability_conditions}
                  </div>
                )}
                {conflict.technical_workaround && (
                  <div>
                    <strong className="text-emerald-300">Technical Workaround:</strong>{' '}
                    {conflict.technical_workaround}
                  </div>
                )}
                {conflict.verification_notes && (
                  <div className="text-[11px] text-slate-400">
                    Audit Note: {conflict.verification_notes}
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
