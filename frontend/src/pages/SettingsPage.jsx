import { RefreshCw, Server, ShieldCheck } from 'lucide-react';

export function SettingsPage({ health, onRefresh }) {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">System Configuration &amp; Runtime Status</h1>
          <p className="mt-1 text-xs text-slate-400">
            Inspects backend readiness without exposing API keys or server-side configuration secrets to the browser.
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Check Backend Health</span>
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 text-xs">
        <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4 space-y-2.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Server className="h-4 w-4 text-sky-400" aria-hidden="true" />
            <span>Runtime Architecture</span>
          </div>
          <div className="flex justify-between border-b border-slate-800 pb-1.5">
            <span className="text-slate-400">Orchestrator</span>
            <span className="font-mono text-slate-100">{health?.architecture || 'custom-python-orchestrator'}</span>
          </div>
          <div className="flex justify-between border-b border-slate-800 pb-1.5">
            <span className="text-slate-400">Google ADK Used</span>
            <span className="font-mono text-emerald-300">{String(health?.adkUsed ?? false)}</span>
          </div>
          <div className="flex justify-between border-b border-slate-800 pb-1.5">
            <span className="text-slate-400">Google Cloud Run Required</span>
            <span className="font-mono text-emerald-300">{String(health?.cloudRunRequired ?? false)}</span>
          </div>
          <div className="flex justify-between border-b border-slate-800 pb-1.5">
            <span className="text-slate-400">Supabase Required</span>
            <span className="font-mono text-emerald-300">{String(health?.supabaseUsed ?? false)}</span>
          </div>
          <div className="flex justify-between border-b border-slate-800 pb-1.5">
            <span className="text-slate-400">Gemini Model</span>
            <span className="font-mono text-amber-300">{health?.geminiModel || 'unset'}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-400">Database Mode</span>
            <span className="font-mono text-sky-300">{health?.databaseMode || 'unknown'}</span>
          </div>
        </section>

        <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4 space-y-2.5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <ShieldCheck className="h-4 w-4 text-emerald-400" aria-hidden="true" />
            <span>Secret &amp; Deployment Posture</span>
          </div>
          <p className="leading-relaxed text-slate-300">
            `GOOGLE_API_KEY` resides exclusively in server-side Python environment variables (Vercel Serverless Functions or local `.env`), never in browser bundles.
          </p>
          <p className="leading-relaxed text-slate-300">
            Persistence uses built-in Python SQLite + JSON cosine vector search (`sqlite_local` locally, or `sqlite_ephemeral_tmp` on Vercel serverless `/tmp`).
          </p>
        </section>
      </div>
    </div>
  );
}
