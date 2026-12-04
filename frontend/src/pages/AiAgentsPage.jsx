import { Bot, Clock, RefreshCw } from 'lucide-react';

export function AiAgentsPage({ agentsData, onRefresh }) {
  const agents = agentsData?.agents || [];
  const jobs = agentsData?.recentJobs || [];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Independent Multi-Agent Engine</h1>
          <p className="mt-1 text-xs text-slate-400">
            Six standalone Python modules orchestrated sequentially by <code className="text-amber-300">backend/orchestrator.py</code> with direct <code className="text-amber-300">google-genai</code> calls (no ADK).
          </p>
        </div>
        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-800"
        >
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Refresh Telemetry</span>
        </button>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        {agents.map((agent, idx) => (
          <article key={agent.agent_name} className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Bot className="h-4 w-4 text-amber-300" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-slate-100">
                  {idx + 1}. {agent.agent_name}
                </h2>
              </div>
              <span className="rounded border border-emerald-400/40 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] uppercase text-emerald-200">
                {agent.status}
              </span>
            </div>
            <p className="mt-1.5 text-xs text-slate-300">{agent.role}</p>
            <div className="mt-2 font-mono text-[11px] text-sky-300">{agent.module_path}</div>
            <div className="mt-3 rounded-lg border border-slate-800 bg-[#070B19] p-2.5 text-[11px] text-slate-300">
              <div>Last Output: {agent.last_output_summary}</div>
              <div className="mt-1 flex items-center gap-1 text-slate-400">
                <Clock className="h-3 w-3" aria-hidden="true" />
                <span>Duration: {agent.last_duration_ms} ms</span>
              </div>
            </div>
          </article>
        ))}
      </div>

      <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
        <h2 className="text-sm font-semibold text-slate-100">Recent Analysis Jobs</h2>
        {jobs.length === 0 ? (
          <p className="mt-2 text-xs text-slate-400">No orchestrator jobs recorded yet.</p>
        ) : (
          <div className="mt-3 space-y-2 text-xs">
            {jobs.map((job) => (
              <div key={job.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800 bg-[#070B19] px-3 py-2">
                <span className="font-mono text-slate-200">{job.id}</span>
                <span className="text-slate-300">{job.system_name}</span>
                <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-amber-300">
                  {job.status} · {job.current_stage} ({job.progress_pct}%)
                </span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
