import {
  Activity,
  Bot,
  FileSearch,
  FileText,
  GitCompare,
  LayoutDashboard,
  Play,
  Scale,
  Settings,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', Icon: LayoutDashboard },
  { id: 'new-analysis', label: 'New Analysis', Icon: Play },
  { id: 'corpus', label: 'Legal Corpus', Icon: FileText },
  { id: 'agents', label: 'AI Agents', Icon: Bot },
  { id: 'conflicts', label: 'Conflict Matrix', Icon: ShieldAlert },
  { id: 'architecture', label: 'Architecture Designer', Icon: ShieldCheck },
  { id: 'amendments', label: 'Amendment Simulator', Icon: GitCompare },
  { id: 'reports', label: 'Compliance Reports', Icon: FileSearch },
  { id: 'settings', label: 'Settings', Icon: Settings },
];

export function Layout({ activePage, onNavigate, health, children }) {
  const geminiReady = Boolean(health?.geminiConfigured);

  return (
    <div className="flex min-h-screen bg-[#070B19] text-slate-100">
      <aside className="flex w-64 shrink-0 flex-col border-r border-slate-800/80 bg-[#0B1124]">
        <div className="border-b border-slate-800/80 px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-amber-400/40 bg-amber-500/15 text-amber-300">
              <Scale className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-wide text-slate-50">LexGuard AI</div>
              <div className="text-[11px] text-slate-400">Compliance Engineering</div>
            </div>
          </div>
        </div>

        <nav aria-label="Primary navigation" className="flex-1 space-y-1 p-3">
          {NAV_ITEMS.map(({ id, label, Icon }) => {
            const active = activePage === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onNavigate(id)}
                aria-current={active ? 'page' : undefined}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-left text-xs font-medium transition ${
                  active
                    ? 'border border-amber-400/40 bg-amber-500/15 text-amber-200'
                    : 'border border-transparent text-slate-300 hover:bg-slate-800/60 hover:text-slate-100'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-3 text-[11px]">
          <div className="rounded-lg border border-slate-800 bg-[#070B19] p-2.5">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Engine</span>
              <span className="font-mono text-emerald-300">Python Orchestrator</span>
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span className="text-slate-400">Gemini API</span>
              <span className={geminiReady ? 'text-emerald-300' : 'text-amber-300'}>
                {geminiReady ? 'Configured' : 'Key Missing'}
              </span>
            </div>
            <div className="mt-1 flex items-center justify-between">
              <span className="text-slate-400">Storage</span>
              <span className="font-mono text-sky-300">
                {health?.databaseMode || 'connecting...'}
              </span>
            </div>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="border-b border-amber-500/30 bg-amber-950/25 px-6 py-2.5 text-xs text-amber-200">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-medium">
              Disclaimer: Outputs are automated compliance-engineering drafts, not formal legal counsel.
            </span>
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-slate-300">
              <Activity className="h-3.5 w-3.5 text-emerald-400" aria-hidden="true" />
              Custom Multi-Agent Pipeline (No ADK / No Cloud Run)
            </span>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto p-6">{children}</main>
      </div>
    </div>
  );
}
