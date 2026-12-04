import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Database,
  FileText,
  Play,
  ShieldAlert,
} from 'lucide-react';

export function DashboardPage({
  documents,
  obligations,
  conflicts,
  reports,
  agentsData,
  onNavigate,
  onSeedDemo,
  busyAction,
}) {
  const verifiedObligations = obligations.filter((o) => o.verification_status === 'VERIFIED').length;
  const unverifiedObligations = obligations.filter((o) => o.verification_status === 'UNVERIFIED').length;

  const conflictBreakdown = [
    {
      name: 'Direct Conflict',
      count: conflicts.filter((c) => c.classification === 'direct_conflict').length,
    },
    {
      name: 'Apparent Conflict',
      count: conflicts.filter((c) => c.classification === 'apparent_conflict').length,
    },
    {
      name: 'Impl. Difficulty',
      count: conflicts.filter((c) => c.classification === 'implementation_difficulty').length,
    },
  ];

  const verificationBreakdown = [
    { name: 'Verified', value: verifiedObligations, color: '#10B981' },
    { name: 'Unverified', value: unverifiedObligations, color: '#F43F5E' },
  ];

  const latestBlueprint = agentsData?.latestBlueprint;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Compliance Engineering Dashboard</h1>
          <p className="mt-1 text-xs text-slate-400">
            Live metrics computed from persisted corpus documents, verification audits, and conflict runs.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={busyAction}
            onClick={onSeedDemo}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-[#0D1529] px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-800 disabled:opacity-50"
          >
            <Database className="h-3.5 w-3.5 text-sky-400" aria-hidden="true" />
            <span>Load Fictional Demo Corpus</span>
          </button>
          <button
            type="button"
            onClick={() => onNavigate('new-analysis')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3.5 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/30"
          >
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Run New Analysis</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Corpus Documents</span>
            <FileText className="h-4 w-4 text-sky-400" aria-hidden="true" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-50">{documents.length}</div>
          <div className="mt-1 text-[11px] text-slate-400">
            {documents.reduce((acc, d) => acc + (d.chunk_count || 0), 0)} indexed statutory sections
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Verified Obligations</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-400" aria-hidden="true" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-300">{verifiedObligations}</div>
          <div className="mt-1 text-[11px] text-slate-400">
            {unverifiedObligations} unverified claim(s) rejected
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Detected Conflicts</span>
            <ShieldAlert className="h-4 w-4 text-rose-400" aria-hidden="true" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-50">{conflicts.length}</div>
          <div className="mt-1 text-[11px] text-slate-400">
            {conflictBreakdown[0].count} direct legal conflict(s)
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Mandatory Rights Gate</span>
            <AlertTriangle className="h-4 w-4 text-amber-400" aria-hidden="true" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-50">
            {latestBlueprint ? latestBlueprint.approval_status : 'NO RUN YET'}
          </div>
          <div className="mt-1 text-[11px] text-slate-400">
            {reports.length} versioned report(s) generated
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <h2 className="text-sm font-semibold text-slate-100">Conflicts by Classification</h2>
          <div className="mt-3 h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={conflictBreakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="name" stroke="#94A3B8" fontSize={11} />
                <YAxis allowDecimals={false} stroke="#94A3B8" fontSize={11} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#0B1124', borderColor: '#334155', fontSize: 12 }}
                />
                <Bar dataKey="count" fill="#F59E0B" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
          <h2 className="text-sm font-semibold text-slate-100">Citation Grounding Audit</h2>
          {verifiedObligations + unverifiedObligations === 0 ? (
            <div className="flex h-56 items-center justify-center text-xs text-slate-400">
              Run an analysis on your corpus to populate live citation verification metrics.
            </div>
          ) : (
            <div className="mt-3 h-56 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={verificationBreakdown}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={45}
                    outerRadius={80}
                    paddingAngle={4}
                  >
                    {verificationBreakdown.map((entry) => (
                      <Cell key={entry.name} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#0B1124', borderColor: '#334155', fontSize: 12 }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </section>
      </div>

      <section className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Bot className="h-4 w-4 text-amber-300" aria-hidden="true" />
            <span>Six Independent Python Agents</span>
          </h2>
          <button
            type="button"
            onClick={() => onNavigate('agents')}
            className="text-xs font-medium text-sky-300 hover:text-sky-200"
          >
            Inspect Agent Telemetry
          </button>
        </div>
        <div className="mt-3 grid grid-cols-1 gap-2.5 md:grid-cols-3">
          {(agentsData?.agents || []).map((agent) => (
            <div
              key={agent.agent_name}
              className="rounded-lg border border-slate-800 bg-[#070B19] p-3 text-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-slate-100">{agent.agent_name}</span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] uppercase text-emerald-300">
                  {agent.status}
                </span>
              </div>
              <p className="mt-1 text-[11px] text-slate-400">{agent.role}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
