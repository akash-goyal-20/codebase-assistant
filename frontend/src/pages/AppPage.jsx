import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  ArrowRight, Github, Upload, Package, Trash2,
  AlertCircle, CheckCircle2, Clock, Layers, ChevronRight
} from 'lucide-react';
import { ingestRepo, getIngestStatus, listRepos, deleteRepo } from '../api/client';
import Navbar from '../components/Navbar';
import './AppPage.css';

const timeAgo = (iso) => {
  if (!iso) return '';
  const s = Math.floor((Date.now() - new Date(iso)) / 1000);
  if (s < 60)    return 'just now';
  if (s < 3600)  return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
};

export default function AppPage() {
  const navigate = useNavigate();
  const [tab, setTab]           = useState('url');
  const [url, setUrl]           = useState('');
  const [repoName, setRepoName] = useState('');
  const [zipFile, setZipFile]   = useState(null);
  const [loading, setLoading]   = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError]       = useState(null);
  const [repos, setRepos]       = useState([]);

  const progressBarRef = useRef(null);

  useEffect(() => { document.title = 'Index Repository · CodebaseAI'; loadRepos(); }, []);

  useEffect(() => {
    if (tab === 'url' && url) {
      const m = url.match(/github\.com\/[\w.-]+\/([\w.-]+)/);
      if (m) setRepoName(m[1].replace(/\.git$/, ''));
    }
  }, [url, tab]);

  useEffect(() => {
    if (progressBarRef.current && progress) {
      progressBarRef.current.style.width = `${progress.pct}%`;
    }
  }, [progress]);

  const loadRepos = async () => {
    try { const r = await listRepos(); setRepos(r.data.repos || []); }
    catch { /* silent */ }
  };

  const handleSubmit = async () => {
    setError(null);
    if (tab === 'url' && !url.trim())  return setError('Please enter a valid GitHub URL.');
    if (tab === 'zip' && !zipFile)     return setError('Please select a ZIP file.');
    if (!repoName.trim())              return setError('Repository name is required.');
    setLoading(true); setProgress(null);
    try {
      let payload;
      if (tab === 'url') {
        payload = { source_type: 'github_url', source_value: url.trim(), repo_name: repoName.trim() };
      } else {
        const b64 = await new Promise((res, rej) => {
          const fr = new FileReader();
          fr.onload = () => res(fr.result.split(',')[1]);
          fr.onerror = rej; fr.readAsDataURL(zipFile);
        });
        payload = { source_type: 'local_zip', source_value: b64, repo_name: repoName.trim() };
      }
      const r = await ingestRepo(payload);
      poll(r.data.repo_id);
    } catch (e) {
      setError(e.response?.data?.detail || 'Failed to start indexing.');
      setLoading(false);
    }
  };

  const poll = (repoId) => {
    const iv = setInterval(async () => {
      try {
        const r = await getIngestStatus(repoId);
        const d = r.data;
        setProgress({ pct: d.progress, indexed: d.indexed_chunks, total: d.total_chunks, status: d.status });
        if (d.status === 'complete') {
          clearInterval(iv);
          await loadRepos();
          setTimeout(() => navigate(`/chat/${repoId}`), 700);
        } else if (d.status === 'failed') {
          clearInterval(iv);
          setError(`Indexing failed: ${d.error || 'Unknown error'}`);
          setLoading(false); setProgress(null);
        }
      } catch { clearInterval(iv); setError('Connection lost during indexing.'); setLoading(false); }
    }, 2000);
  };

  const handleDelete = async (e, rid) => {
    e.stopPropagation();
    if (!window.confirm('Delete this repository index? This cannot be undone.')) return;
    try { await deleteRepo(rid); setRepos(p => p.filter(r => r.repo_id !== rid)); }
    catch { /* silent */ }
  };

  return (
    <div className="app-container">
      <Navbar />

      {/* Page content — vertically centered */}
      <div className="app-content">
        <div className="app-grid">

          {/* ── Left: Form ── */}
          <div className="app-left-section">
            {/* Page header — consistent 32px bottom margin */}
            <div className="app-left-header">
              <h1 className="app-left-title">
                Index a repository
              </h1>
              <p className="app-left-desc">
                Paste a GitHub URL or upload a ZIP — we'll chunk, embed, and index it in seconds.
              </p>
            </div>

            {/* Card */}
            <div className="app-card">
              {/* Tabs */}
              <div className="app-tabs-row">
                {[
                  { k: 'url', label: 'GitHub URL', Icon: Github },
                  { k: 'zip', label: 'Upload ZIP', Icon: Upload },
                ].map(({ k, label, Icon }) => (
                  <button key={k} onClick={() => { setTab(k); setError(null); setProgress(null); }} className={`app-tab-btn ${tab === k ? 'active' : ''}`}>
                    <Icon size={13} strokeWidth={2} />
                    {label}
                  </button>
                ))}
              </div>

              {/* Source input */}
              {tab === 'url' ? (
                <div className="app-field-container">
                  <label className="app-field-label">
                    Repository URL
                  </label>
                  <input
                    type="text"
                    placeholder="https://github.com/owner/repository"
                    value={url} onChange={e => setUrl(e.target.value)} disabled={loading}
                    className="app-input-field"
                  />
                </div>
              ) : (
                <div className="app-field-container">
                  <label className="app-field-label">
                    ZIP Archive
                  </label>
                  <input type="file" accept=".zip" disabled={loading}
                         onChange={e => { const f = e.target.files?.[0]; if (f) { setZipFile(f); if (!repoName) setRepoName(f.name.replace(/\.zip$/, '')); } }}
                         className="hidden-file-input" id="zip-input" />
                  <label htmlFor="zip-input" className={`zip-upload-label ${zipFile ? 'has-file' : ''}`}>
                    <Upload size={14} color="var(--text-muted)" strokeWidth={2} />
                    {zipFile ? zipFile.name : 'Click to upload a ZIP file'}
                  </label>
                </div>
              )}

              {/* Repo name */}
              <div className="app-field-container-large">
                <label className="app-field-label">
                  Repository Name
                </label>
                <input
                  type="text" placeholder="my-project"
                  value={repoName} onChange={e => setRepoName(e.target.value)} disabled={loading}
                  className="app-input-field"
                />
              </div>

              {/* Progress */}
              {progress && (
                <div className="app-progress-box">
                  <div className="app-progress-header">
                    <span className={`app-progress-title ${progress.status === 'complete' ? 'status-complete' : ''}`}>
                      {progress.status === 'complete'
                        ? <><CheckCircle2 size={13} /> Complete — redirecting</>
                        : <>Indexing chunks...</>}
                    </span>
                    <span className="app-progress-pct">
                      {progress.pct}%{progress.total > 0 && ` · ${progress.indexed}/${progress.total}`}
                    </span>
                  </div>
                  <div className="app-progress-bar-container">
                    <div
                      ref={progressBarRef}
                      className={`app-progress-bar-fill ${progress.status === 'complete' ? 'status-complete' : ''}`}
                    />
                  </div>
                </div>
              )}

              {/* Error */}
              {error && (
                <div className="app-error-box">
                  <AlertCircle size={14} strokeWidth={2} className="app-error-icon" />
                  <span className="app-error-text">{error}</span>
                  <button onClick={() => { setError(null); setLoading(false); setProgress(null); }}
                          className="app-error-retry">
                    Retry
                  </button>
                </div>
              )}

              {/* Submit */}
              <button onClick={handleSubmit} disabled={loading} className="app-submit-btn">
                {loading ? (
                  <>
                    <span className="app-submit-spinner" />
                    Analyzing...
                  </>
                ) : (
                  <>Analyze Repository <ArrowRight size={15} strokeWidth={2.5} /></>
                )}
              </button>
            </div>
          </div>

          {/* ── Right: Indexed Repos ── */}
          <div className="app-right-section">
            {/* Section header — same visual baseline as left */}
            <div className="app-right-header">
              <div className="app-right-title-row">
                <h2 className="app-right-title">
                  Repositories
                </h2>
                <span className="app-right-badge">
                  {repos.length} indexed
                </span>
              </div>
              <p className="app-right-desc">
                Click any repository to open the chat workspace.
              </p>
            </div>

            {/* Panel card — same border-radius + shadow as form card */}
            <div className="app-repos-panel">
              {repos.length === 0 ? (
                <div className="app-repos-empty">
                  <div className="app-repos-empty-icon">
                    <Package size={20} strokeWidth={1.5} color="var(--text-muted)" />
                  </div>
                  <div>
                    <p className="app-repos-empty-title">
                      No repositories yet
                    </p>
                    <p className="app-repos-empty-desc">Index your first repository to get started.</p>
                  </div>
                </div>
              ) : (
                repos.map((repo, idx) => (
                  <div
                    key={repo.repo_id}
                    onClick={() => navigate(`/chat/${repo.repo_id}`)}
                    className="app-repo-item"
                  >
                    {/* Icon */}
                    <div className="app-repo-icon-wrap">
                      <Layers size={16} color="var(--primary)" strokeWidth={1.75} />
                    </div>

                    {/* Info */}
                    <div className="app-repo-info">
                      <div className="app-repo-name">
                        {repo.repo_name || repo.repo_id}
                      </div>
                      <div className="app-repo-details-row">
                        <span className="app-repo-id">
                          #{repo.repo_id.slice(0, 8)}
                        </span>
                        <span className="app-repo-dot" />
                        <span className="app-repo-chunks">
                          {repo.total_chunks} chunks
                        </span>
                        {repo.indexed_at && (
                          <>
                            <span className="app-repo-dot" />
                            <span className="app-repo-time">
                              <Clock size={10} strokeWidth={2} /> {timeAgo(repo.indexed_at)}
                            </span>
                          </>
                        )}
                      </div>
                    </div>

                    {/* Status + actions */}
                    <div className="app-repo-status-actions">
                      <span className="app-repo-status-ready">
                        <CheckCircle2 size={9} strokeWidth={2.5} /> Ready
                      </span>
                      <button
                        onClick={e => handleDelete(e, repo.repo_id)}
                        title="Delete repository"
                        className="app-repo-delete-btn"
                      >
                        <Trash2 size={12} strokeWidth={2} />
                      </button>
                      <ChevronRight size={14} color="var(--text-muted)" strokeWidth={2} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}

