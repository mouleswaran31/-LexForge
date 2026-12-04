import { useEffect, useState } from 'react';
import { Download, FileCheck2, ShieldAlert } from 'lucide-react';

export function ComplianceReportsPage({ reports }) {
  const [selectedId, setSelectedId] = useState('');

  useEffect(() => {
    if (!selectedId && reports.length > 0) {
      setSelectedId(reports[0].id);
    }
  }, [reports, selectedId]);

  const active = reports.find((r) => r.id === selectedId) || reports[0];

  const handleExportJson = () => {
    if (!active) return;
    const blob = new Blob([JSON.stringify(active, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `lexguard-report-v${active.version}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Compliance Engineering Reports</h1>
          <p className="mt-1 text-xs text-slate-400">
            Versioned reports separating verified verbatim obligations from rejected UNVERIFIED claims.
          </p>
        </div>

        {active && (
          <div className="flex items-center gap-2 text-xs">
            <select
              aria-label="Select report version"
              value={active.id}
              onChange={(e) => setSelectedId(e.target.value)}
              className="rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-1.5 text-slate-100"
            >
              {reports.map((r) => (
                <option key={r.id} value={r.id}>
                  v{r.version} — {r.system_name} {r.is_simulated_amendment ? '[Simulated]' : ''}
                </option>
              ))}
            </select>
            <button
              type="button"
              onClick={handleExportJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-1.5 font-semibold text-slate-200 hover:bg-slate-800"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Export JSON</span>
            </button>
          </div>
        )}
      </div>

      {!active ? (
        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-6 text-xs text-slate-400">
          No reports generated yet. Run an analysis in New Analysis first.
        </div>
      ) : (
        <div className="space-y-4 text-xs">
          <div className="rounded-xl border border-amber-500/40 bg-amber-950/25 p-3 text-amber-200">
            {active.disclaimer}
          </div>

          <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-slate-100">
                Report v{active.version} — {active.system_name}
              </h2>
              <span className="font-mono text-slate-400">{active.created_at}</span>
            </div>
            <p className="mt-2 text-slate-200">{active.executive_summary}</p>
            <div className="mt-3 flex flex-wrap gap-3 font-mono text-[11px]">
              <span className="text-emerald-300">Verified Claims: {active.verified_claims_count}</span>
              <span className="text-rose-300">Rejected Unverified Claims: {active.unverified_claims_count}</span>
              <span className="text-amber-300">Architecture: {active.architecture?.approval_status}</span>
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <h3 className="flex items-center gap-1.5 text-sm font-semibold text-emerald-300">
              <FileCheck2 className="h-4 w-4" aria-hidden="true" />
              <span>Verified Obligations ({active.verified_obligations.length})</span>
            </h3>
            <div className="mt-3 space-y-2">
              {active.verified_obligations.map((ob) => (
                <div key={ob.id} className="rounded-lg border border-slate-800 bg-[#070B19] p-3">
                  <div className="flex items-center justify-between font-mono text-[11px] text-sky-300">
                    <span>
                      {ob.regulation_name} · {ob.section_number}
                    </span>
                    <span>Page {ob.page_number} · VERIFIED</span>
                  </div>
                  <p className="mt-1 text-slate-100">{ob.summary}</p>
                  <blockquote className="mt-1.5 border-l-2 border-emerald-400/50 pl-2 italic text-slate-300">
                    &ldquo;{ob.exact_quotation}&rdquo;
                  </blockquote>
                </div>
              ))}
            </div>
          </section>

          {active.unverified_obligations.length > 0 && (
            <section className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4">
              <h3 className="flex items-center gap-1.5 text-sm font-semibold text-rose-200">
                <ShieldAlert className="h-4 w-4" aria-hidden="true" />
                <span>Excluded UNVERIFIED Claims ({active.unverified_obligations.length})</span>
              </h3>
              <div className="mt-3 space-y-2">
                {active.unverified_obligations.map((ob) => (
                  <div key={ob.id} className="rounded-lg border border-rose-500/30 bg-[#070B19] p-3">
                    <div className="font-mono text-[11px] text-rose-300">
                      UNVERIFIED: {ob.verification_reason}
                    </div>
                    <p className="mt-1 text-slate-300">&ldquo;{ob.exact_quotation}&rdquo;</p>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </div>
  );
}
