import { CheckCircle2, Lock, ShieldAlert, ShieldCheck } from 'lucide-react';

export function ArchitectureDesignerPage({ agentsData, onNavigate }) {
  const blueprint = agentsData?.latestBlueprint;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Compliance Architecture Designer</h1>
          <p className="mt-1 text-xs text-slate-400">
            Technical safeguards bounded by deterministic Mandatory Rights Protection (never weakens erasure, breach deadlines, or consent).
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('new-analysis')}
          className="rounded-lg border border-amber-400/50 bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/30"
        >
          Test New Architecture Controls
        </button>
      </div>

      {!blueprint ? (
        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-6 text-xs text-slate-400">
          No architecture blueprint generated yet. Run an analysis in New Analysis to evaluate controls.
        </div>
      ) : (
        <div className="space-y-4">
          <section
            aria-label="Mandatory rights gate status"
            className={`rounded-xl border p-4 text-xs ${
              blueprint.approval_status === 'BLOCKED'
                ? 'border-rose-500/50 bg-rose-500/15 text-rose-100'
                : blueprint.approval_status === 'CONDITIONAL'
                  ? 'border-amber-500/50 bg-amber-500/15 text-amber-100'
                  : 'border-emerald-500/50 bg-emerald-500/15 text-emerald-100'
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 font-bold">
                {blueprint.approval_status === 'BLOCKED' ? (
                  <Lock className="h-4 w-4 text-rose-300" aria-hidden="true" />
                ) : (
                  <ShieldCheck className="h-4 w-4 text-emerald-300" aria-hidden="true" />
                )}
                <span>Mandatory Rights Gate: {blueprint.approval_status}</span>
              </div>
              <span className="font-mono text-[11px]">Blueprint v{blueprint.version}</span>
            </div>
            <p className="mt-2 leading-relaxed">{blueprint.system_summary}</p>
            {(blueprint.blocked_reasons || []).length > 0 && (
              <div role="alert" className="mt-3 rounded-lg border border-rose-500/40 bg-[#070B19] p-3 text-rose-200">
                <div className="flex items-center gap-1.5 font-semibold">
                  <ShieldAlert className="h-4 w-4 text-rose-300" aria-hidden="true" />
                  <span>Approval Blocked — Non-Overridable Statutory Rights Violation</span>
                </div>
                <ul className="mt-1.5 list-disc space-y-1 pl-5">
                  {blueprint.blocked_reasons.map((reason, idx) => (
                    <li key={idx}>{reason}</li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <h2 className="text-sm font-semibold text-slate-100">Deterministic Rights Verification Checks</h2>
            <div className="mt-3 space-y-2 text-xs">
              {(blueprint.rights_checks || []).map((check, i) => (
                <div key={i} className="flex flex-wrap items-start justify-between gap-2 rounded-lg border border-slate-800 bg-[#070B19] p-3">
                  <div>
                    <div className="font-semibold text-slate-100">
                      {check.component_name} · {check.rule_id}
                    </div>
                    <div className="mt-1 text-slate-300">{check.explanation}</div>
                    <div className="mt-1 font-mono text-[11px] text-slate-400">
                      Ref: {check.statutory_reference}
                    </div>
                  </div>
                  <span
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 font-mono text-[10px] font-semibold ${
                      check.passed
                        ? 'bg-emerald-500/20 text-emerald-200'
                        : 'bg-rose-500/20 text-rose-200'
                    }`}
                  >
                    {check.passed ? <CheckCircle2 className="h-3 w-3" aria-hidden="true" /> : <ShieldAlert className="h-3 w-3" aria-hidden="true" />}
                    {check.passed ? 'PASS' : 'BLOCKED'}
                  </span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <h2 className="text-sm font-semibold text-slate-100">Engineered System Components</h2>
            <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
              {(blueprint.components || []).map((comp, i) => (
                <article key={i} className="rounded-lg border border-slate-800 bg-[#070B19] p-3 text-xs">
                  <div className="font-semibold text-amber-300">{comp.component_name}</div>
                  <p className="mt-1 text-slate-300">{comp.purpose}</p>
                  <ul className="mt-2 list-disc space-y-0.5 pl-4 text-slate-200">
                    {(comp.safeguards || []).map((sg, idx) => (
                      <li key={idx}>{sg}</li>
                    ))}
                  </ul>
                </article>
              ))}
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
