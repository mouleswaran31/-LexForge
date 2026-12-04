import { useState } from 'react';
import { Database, FileText, Search, Upload } from 'lucide-react';
import { extractApiError, uploadDocument } from '../services/api.js';

export function LegalCorpusPage({ documents, onRefresh, onSeedDemo, busyAction }) {
  const [title, setTitle] = useState('');
  const [regCode, setRegCode] = useState('');
  const [jurisdiction, setJurisdiction] = useState('European Union');
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [searchTerm, setSearchTerm] = useState('');

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Select a PDF or plain-text statutory file to upload.');
      return;
    }
    setError('');
    setMessage('');
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('title', title || file.name);
      fd.append('regulation_code', regCode || 'CUSTOM-REG');
      fd.append('jurisdiction', jurisdiction || 'General');
      const res = await uploadDocument(fd);
      setMessage(`Indexed "${res.title}" (${res.page_count} page(s), ${res.chunk_count} section chunks).`);
      setTitle('');
      setRegCode('');
      setFile(null);
      await onRefresh();
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setUploading(false);
    }
  };

  const filteredDocs = documents.filter((d) => {
    const q = searchTerm.trim().toLowerCase();
    if (!q) return true;
    return (
      d.title.toLowerCase().includes(q) ||
      d.regulation_code.toLowerCase().includes(q) ||
      (d.chunks || []).some((c) => c.content.toLowerCase().includes(q) || c.section_number.toLowerCase().includes(q))
    );
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Legal Corpus &amp; PyMuPDF Section Index</h1>
          <p className="mt-1 text-xs text-slate-400">
            Upload statutory PDFs or text regulations. Every extracted chunk retains exact section numbers and page numbers.
          </p>
        </div>
        <button
          type="button"
          disabled={busyAction}
          onClick={onSeedDemo}
          className="inline-flex items-center gap-1.5 rounded-lg border border-sky-400/40 bg-sky-500/15 px-3 py-2 text-xs font-semibold text-sky-200 hover:bg-sky-500/25 disabled:opacity-50"
        >
          <Database className="h-3.5 w-3.5" aria-hidden="true" />
          <span>Load Fictional Demo Corpus</span>
        </button>
      </div>

      <form onSubmit={handleUpload} className="grid grid-cols-1 gap-3 rounded-xl border border-slate-800 bg-[#0D1529] p-4 md:grid-cols-4">
        <input
          type="text"
          placeholder="Document Title (e.g. EU AI Act Draft)"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          required
          className="rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-xs text-slate-100"
        />
        <input
          type="text"
          placeholder="Regulation Code (e.g. GDPR-2016)"
          value={regCode}
          onChange={(e) => setRegCode(e.target.value)}
          required
          className="rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-xs text-slate-100"
        />
        <input
          type="text"
          placeholder="Jurisdiction"
          value={jurisdiction}
          onChange={(e) => setJurisdiction(e.target.value)}
          className="rounded-lg border border-slate-700 bg-[#070B19] px-3 py-2 text-xs text-slate-100"
        />
        <div className="flex items-center gap-2">
          <input
            type="file"
            accept=".pdf,.txt,.md"
            onChange={(e) => setFile(e.target.files?.[0] || null)}
            className="min-w-0 flex-1 text-[11px] text-slate-300"
          />
          <button
            type="submit"
            disabled={uploading}
            className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-amber-400/50 bg-amber-500/20 px-3 py-2 text-xs font-semibold text-amber-100 hover:bg-amber-500/30 disabled:opacity-50"
          >
            <Upload className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{uploading ? 'Indexing...' : 'Upload'}</span>
          </button>
        </div>
      </form>

      {error && (
        <div role="alert" className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          {message}
        </div>
      )}

      <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#0D1529] px-3 py-2">
        <Search className="h-4 w-4 text-slate-400" aria-hidden="true" />
        <input
          type="text"
          placeholder="Search regulation codes, sections, or verbatim statutory clauses..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="w-full bg-transparent text-xs text-slate-100 focus:outline-none"
        />
      </div>

      <div className="space-y-4">
        {filteredDocs.map((doc) => (
          <article key={doc.id} className="rounded-xl border border-slate-800 bg-[#0D1529] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <FileText className="h-4 w-4 text-sky-400" aria-hidden="true" />
                <h2 className="text-sm font-semibold text-slate-100">{doc.title}</h2>
              </div>
              <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                <span className="rounded bg-slate-800 px-2 py-0.5 font-mono text-slate-200">
                  {doc.regulation_code} v{doc.version}
                </span>
                {doc.is_fictional_demo && (
                  <span className="rounded border border-sky-400/40 bg-sky-500/15 px-2 py-0.5 text-sky-200">
                    FICTIONAL DEMO CORPUS
                  </span>
                )}
                {doc.is_simulated && (
                  <span className="rounded border border-amber-400/40 bg-amber-500/15 px-2 py-0.5 text-amber-200">
                    SIMULATED AMENDMENT
                  </span>
                )}
                <span className="text-slate-400">
                  {doc.page_count} page(s) · {doc.chunk_count} chunk(s)
                </span>
              </div>
            </div>

            <div className="mt-3 space-y-2">
              {(doc.chunks || []).map((chunk) => (
                <div key={chunk.id} className="rounded-lg border border-slate-800 bg-[#070B19] p-3 text-xs">
                  <div className="flex items-center justify-between font-mono text-[11px] text-amber-300">
                    <span>
                      {chunk.section_number} {chunk.section_title ? `— ${chunk.section_title}` : ''}
                    </span>
                    <span className="text-slate-400">Page {chunk.page_number}</span>
                  </div>
                  <p className="mt-1.5 whitespace-pre-wrap leading-relaxed text-slate-200">
                    {chunk.content}
                  </p>
                </div>
              ))}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
