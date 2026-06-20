import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  GitBranch, Plus, Search, Layers, Trash2, CheckCircle2
} from 'lucide-react';
import { listRepos, deleteRepo } from '../api/client';
import ThemeToggle from './ThemeToggle';
import './Sidebar.css';

export default function Sidebar({ currentRepoId }) {
  const navigate = useNavigate();
  const [repos, setRepos]   = useState([]);
  const [search, setSearch] = useState('');

  useEffect(() => { load(); }, []);

  const load = async () => {
    try { const r = await listRepos(); setRepos(r.data.repos || []); }
    catch { /* silent */ }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await deleteRepo(id);
      setRepos(p => p.filter(r => r.repo_id !== id));
      if (id === currentRepoId) navigate('/app');
    } catch { /* silent */ }
  };

  const filtered = repos.filter(r =>
    (r.repo_name || r.repo_id).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <aside className="sidebar-aside">
      {/* ── Logo ── */}
      <div className="sidebar-logo-container">
        <button onClick={() => navigate('/')} className="sidebar-logo-btn">
          <div className="sidebar-logo-icon">
            <GitBranch size={13} color="#fff" strokeWidth={2.5} />
          </div>
          <span className="sidebar-logo-text">
            Codebase<span className="logo-highlight">AI</span>
          </span>
        </button>
        <ThemeToggle size="sm" />
      </div>

      {/* ── New Repo button ── */}
      <div className="sidebar-new-btn-container">
        <button onClick={() => navigate('/app')} className="sidebar-new-btn">
          <Plus size={13} strokeWidth={2.5} />
          New repository
        </button>
      </div>

      {/* ── Search ── */}
      <div className="sidebar-search-container">
        <div className="sidebar-search-wrap">
          <Search size={12} color="var(--text-muted)" strokeWidth={2} className="sidebar-search-icon" />
          <input type="text" placeholder="Search…" value={search}
                 onChange={e => setSearch(e.target.value)}
                 className="sidebar-search-input"
          />
        </div>
      </div>

      {/* ── Section label ── */}
      <div className="sidebar-section-header">
        <span>Repositories</span>
        <span className="sidebar-badge">{filtered.length}</span>
      </div>

      {/* ── Repo list ── */}
      <div className="sidebar-list">
        {filtered.length === 0 ? (
          <div className="sidebar-empty">
            No repositories indexed yet.
          </div>
        ) : filtered.map(repo => {
          const active = repo.repo_id === currentRepoId;
          return (
            <div key={repo.repo_id}
              className={`sidebar-row ${active ? 'active' : ''}`}
              onClick={() => navigate(`/chat/${repo.repo_id}`)}
            >
              {/* Icon */}
              <div className="sidebar-row-icon">
                <Layers size={13} color={active ? 'var(--primary)' : 'var(--text-muted)'} strokeWidth={1.75} />
              </div>

              {/* Text */}
              <div className="sidebar-row-info">
                <div className="sidebar-row-name">
                  {repo.repo_name || repo.repo_id}
                </div>
                <div className="sidebar-row-details">
                  <CheckCircle2 size={9} strokeWidth={2.5} color="var(--green)" />
                  {repo.total_chunks} chunks
                </div>
              </div>

              {/* Delete */}
              <button onClick={e => handleDelete(e, repo.repo_id)}
                      className="sidebar-del"
                      title="Delete">
                <Trash2 size={11} strokeWidth={2} />
              </button>
            </div>
          );
        })}
      </div>
    </aside>
  );
}
