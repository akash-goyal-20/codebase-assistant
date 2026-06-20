import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { ingestRepo, getIngestStatus, listRepos, deleteRepo } from '../api/client';

export default function RepoInput() {
  const navigate = useNavigate();

  const [tab, setTab] = useState("url");
  const [url, setUrl] = useState("");
  const [repoName, setRepoName] = useState("");
  const [zipFile, setZipFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState(null);
  const [existingRepos, setExistingRepos] = useState([]);

  const progressBarRef = useRef(null);

  useEffect(() => { loadExistingRepos(); }, []);

  useEffect(() => {
    if (progressBarRef.current && progress) {
      progressBarRef.current.style.width = `${progress.percent}%`;
    }
  }, [progress]);

  const loadExistingRepos = async () => {
    try {
      const res = await listRepos();
      setExistingRepos(res.data.repos || []);
    } catch { /* silent */ }
  };

  useEffect(() => {
    if (tab === "url" && url) {
      const match = url.match(/github\.com\/[\w.-]+\/([\w.-]+)/);
      if (match) setRepoName(match[1].replace(/\.git$/, ''));
    }
  }, [url, tab]);

  const handleSubmit = async () => {
    setError(null);
    if (tab === "url" && !url.trim()) return setError("Please enter a GitHub URL");
    if (tab === "zip" && !zipFile) return setError("Please select a ZIP file");
    if (!repoName.trim()) return setError("Please enter a repository name");

    setLoading(true);
    setProgress(null);

    try {
      let payload;
      if (tab === "url") {
        payload = { source_type: "github_url", source_value: url.trim(), repo_name: repoName.trim() };
      } else {
        const base64 = await readFileAsBase64(zipFile);
        payload = { source_type: "local_zip", source_value: base64, repo_name: repoName.trim() };
      }

      const res = await ingestRepo(payload);
      pollIngestionStatus(res.data.repo_id);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to start ingestion");
      setLoading(false);
    }
  };

  const pollIngestionStatus = (repoId) => {
    const interval = setInterval(async () => {
      try {
        const res = await getIngestStatus(repoId);
        const d = res.data;
        setProgress({ percent: d.progress, indexed: d.indexed_chunks, total: d.total_chunks, status: d.status });

        if (d.status === "complete") {
          clearInterval(interval);
          setTimeout(() => navigate(`/chat/${repoId}`), 600);
        } else if (d.status === "failed") {
          clearInterval(interval);
          setError(d.error || "Ingestion failed");
          setLoading(false);
          setProgress(null);
        }
      } catch {
        clearInterval(interval);
        setError("Failed to check status");
        setLoading(false);
      }
    }, 2000);
  };

  const readFileAsBase64 = (file) =>
    new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(reader.result.split(",")[1]);
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });

  const handleDelete = async (e, repoId) => {
    e.stopPropagation();
    try {
      await deleteRepo(repoId);
      setExistingRepos(prev => prev.filter(r => r.repo_id !== repoId));
    } catch { /* silent */ }
  };

  return (
    <div className="w-full max-w-lg space-y-6 animate-fade-in-up">
      {/* Card */}
      <div className="glass rounded-[var(--radius-lg)] p-6 space-y-5 glow-primary">
        {/* Tabs */}
        <div className="flex gap-1 bg-[var(--color-bg)] rounded-[var(--radius-sm)] p-1">
          {[
            { key: "url", label: "GitHub Repository", icon: "🔗" },
            { key: "zip", label: "Upload ZIP", icon: "📁" },
          ].map(t => (
            <button
              key={t.key}
              onClick={() => { setTab(t.key); setError(null); }}
              className={`flex-1 py-2.5 px-4 rounded-[6px] text-xs font-medium
                         transition-all cursor-pointer flex items-center justify-center gap-2
                ${tab === t.key
                  ? "bg-[var(--color-primary)] text-white shadow-md"
                  : "text-[var(--color-muted)] hover:text-[var(--color-text)]"
                }`}
            >
              <span>{t.icon}</span> {t.label}
            </button>
          ))}
        </div>

        {/* Inputs */}
        {tab === "url" ? (
          <input
            type="text"
            placeholder="https://github.com/owner/repo"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            disabled={loading}
            className="w-full bg-[var(--color-bg)] border border-[var(--color-border)]
                       text-[var(--color-text)] rounded-[var(--radius-md)] px-4 py-3 text-sm
                       placeholder-[var(--color-muted)]
                       focus:outline-none focus:border-[var(--color-primary)]
                       focus:ring-1 focus:ring-[var(--color-primary)]/20
                       disabled:opacity-50 transition-all"
          />
        ) : (
          <input
            type="file"
            accept=".zip"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) { setZipFile(f); if (!repoName) setRepoName(f.name.replace(/\.zip$/, '')); }
            }}
            disabled={loading}
            className="w-full bg-[var(--color-bg)] border border-[var(--color-border)]
                       text-[var(--color-text)] rounded-[var(--radius-md)] px-4 py-3 text-sm
                       file:mr-3 file:py-1 file:px-3 file:rounded-[var(--radius-sm)]
                       file:border-0 file:text-xs file:font-medium
                       file:bg-[var(--color-primary)] file:text-white file:cursor-pointer
                       disabled:opacity-50"
          />
        )}

        <div className="space-y-1.5">
          <label className="text-xs text-[var(--color-muted)] font-medium ml-1">
            Repository Name
          </label>
          <input
            type="text"
            placeholder="my-project"
            value={repoName}
            onChange={(e) => setRepoName(e.target.value)}
            disabled={loading}
            className="w-full bg-[var(--color-bg)] border border-[var(--color-border)]
                       text-[var(--color-text)] rounded-[var(--radius-md)] px-4 py-2.5 text-sm
                       placeholder-[var(--color-muted)]
                       focus:outline-none focus:border-[var(--color-primary)]
                       disabled:opacity-50 transition-all"
          />
        </div>

        {/* Progress */}
        {progress && (
          <div className="space-y-2 animate-fade-in">
            <div className="w-full h-1.5 bg-[var(--color-bg)] rounded-full overflow-hidden">
              <div
                ref={progressBarRef}
                className="h-full bg-gradient-to-r from-[var(--color-primary)] to-[var(--color-secondary)]
                           rounded-full transition-all duration-700"
              />
            </div>
            <p className="text-xs text-center">
              {progress.status === "complete" ? (
                <span className="text-[var(--color-green)]">✓ Complete! Opening workspace...</span>
              ) : (
                <span className="text-[var(--color-muted)]">
                  Indexing... {progress.percent}%
                  {progress.total > 0 && ` (${progress.indexed}/${progress.total} chunks)`}
                </span>
              )}
            </p>
          </div>
        )}

        {/* Error */}
        {error && (
          <p className="text-xs text-[var(--color-red)] bg-[var(--color-red)]/8
                        rounded-[var(--radius-sm)] px-4 py-2.5 border border-[var(--color-red)]/15">
            {error}
          </p>
        )}

        {/* Submit */}
        <button
          onClick={handleSubmit}
          disabled={loading}
          className="w-full py-3 rounded-[var(--radius-md)] bg-[var(--color-primary)]
                     hover:bg-[var(--color-primary-hover)] text-white text-sm
                     font-semibold transition-all disabled:opacity-40
                     disabled:cursor-not-allowed cursor-pointer glow-primary"
        >
          {loading ? (
            <span className="flex items-center justify-center gap-2">
              <span className="w-4 h-4 border-2 border-white/30 border-t-white
                               rounded-full animate-spin" />
              Analyzing...
            </span>
          ) : (
            "Analyze Repository →"
          )}
        </button>
      </div>

      {/* Existing repos */}
      {existingRepos.length > 0 && (
        <div className="space-y-3 animate-fade-in-up delay-200 opacity-0">
          <div className="flex items-center gap-3">
            <div className="flex-1 h-px bg-[var(--color-border)]" />
            <span className="text-xs text-[var(--color-muted)] font-medium">
              Previously Indexed
            </span>
            <div className="flex-1 h-px bg-[var(--color-border)]" />
          </div>

          <div className="grid gap-2">
            {existingRepos.map((repo) => (
              <div
                key={repo.repo_id}
                onClick={() => navigate(`/chat/${repo.repo_id}`)}
                className="flex items-center justify-between glass rounded-[var(--radius-md)]
                           px-4 py-3 hover:bg-[var(--color-surface-light)]
                           cursor-pointer group transition-all"
              >
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-[var(--radius-sm)] bg-[var(--color-green)]/10
                                  flex items-center justify-center">
                    <span className="text-[var(--color-green)] text-xs">✓</span>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-[var(--color-text)]">
                      {repo.repo_name || repo.repo_id}
                    </p>
                    <p className="text-[10px] text-[var(--color-muted)]">
                      {repo.total_chunks} chunks · Ready
                    </p>
                  </div>
                </div>
                <button
                  onClick={(e) => handleDelete(e, repo.repo_id)}
                  className="text-[var(--color-muted)] hover:text-[var(--color-red)]
                             opacity-0 group-hover:opacity-100 transition-all text-xs cursor-pointer"
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
