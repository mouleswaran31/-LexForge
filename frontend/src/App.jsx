import { useCallback, useEffect, useState } from 'react';
import { Layout } from './components/Layout.jsx';
import { DashboardPage } from './pages/DashboardPage.jsx';
import { NewAnalysisPage } from './pages/NewAnalysisPage.jsx';
import { LegalCorpusPage } from './pages/LegalCorpusPage.jsx';
import { AiAgentsPage } from './pages/AiAgentsPage.jsx';
import { ConflictMatrixPage } from './pages/ConflictMatrixPage.jsx';
import { ArchitectureDesignerPage } from './pages/ArchitectureDesignerPage.jsx';
import { AmendmentSimulatorPage } from './pages/AmendmentSimulatorPage.jsx';
import { ComplianceReportsPage } from './pages/ComplianceReportsPage.jsx';
import { SettingsPage } from './pages/SettingsPage.jsx';
import {
  extractApiError,
  fetchAgentsStatus,
  fetchAmendmentsHistory,
  fetchConflicts,
  fetchDocuments,
  fetchHealth,
  fetchObligations,
  fetchReports,
  seedDemoCorpus,
} from './services/api.js';

export function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [health, setHealth] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [obligations, setObligations] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [reports, setReports] = useState([]);
  const [amendments, setAmendments] = useState([]);
  const [agentsData, setAgentsData] = useState(null);
  const [globalError, setGlobalError] = useState('');
  const [busyAction, setBusyAction] = useState(false);

  const refreshAll = useCallback(async () => {
    try {
      const [h, docs, obs, confs, reps, amends, ag] = await Promise.all([
        fetchHealth(),
        fetchDocuments(),
        fetchObligations(),
        fetchConflicts(),
        fetchReports(),
        fetchAmendmentsHistory(),
        fetchAgentsStatus(),
      ]);
      setHealth(h);
      setDocuments(docs);
      setObligations(obs);
      setConflicts(confs);
      setReports(reps);
      setAmendments(amends);
      setAgentsData(ag);
      setGlobalError('');
    } catch (err) {
      setGlobalError(extractApiError(err));
    }
  }, []);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const handleSeedDemo = async () => {
    setBusyAction(true);
    setGlobalError('');
    try {
      await seedDemoCorpus();
      await refreshAll();
    } catch (err) {
      setGlobalError(extractApiError(err));
    } finally {
      setBusyAction(false);
    }
  };

  return (
    <Layout activePage={activePage} onNavigate={setActivePage} health={health}>
      {globalError && (
        <div role="alert" className="mb-4 rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          Backend notice: {globalError}
        </div>
      )}

      {activePage === 'dashboard' && (
        <DashboardPage
          documents={documents}
          obligations={obligations}
          conflicts={conflicts}
          reports={reports}
          agentsData={agentsData}
          onNavigate={setActivePage}
          onSeedDemo={handleSeedDemo}
          busyAction={busyAction}
        />
      )}
      {activePage === 'new-analysis' && (
        <NewAnalysisPage
          documents={documents}
          onAnalysisCompleted={refreshAll}
          onNavigate={setActivePage}
        />
      )}
      {activePage === 'corpus' && (
        <LegalCorpusPage
          documents={documents}
          onRefresh={refreshAll}
          onSeedDemo={handleSeedDemo}
          busyAction={busyAction}
        />
      )}
      {activePage === 'agents' && (
        <AiAgentsPage agentsData={agentsData} onRefresh={refreshAll} />
      )}
      {activePage === 'conflicts' && <ConflictMatrixPage conflicts={conflicts} />}
      {activePage === 'architecture' && (
        <ArchitectureDesignerPage agentsData={agentsData} onNavigate={setActivePage} />
      )}
      {activePage === 'amendments' && (
        <AmendmentSimulatorPage
          documents={documents}
          amendments={amendments}
          onRefresh={refreshAll}
        />
      )}
      {activePage === 'reports' && <ComplianceReportsPage reports={reports} />}
      {activePage === 'settings' && <SettingsPage health={health} onRefresh={refreshAll} />}
    </Layout>
  );
}

export default App;
