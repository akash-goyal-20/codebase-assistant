import { useState, useRef, useEffect } from 'react';
import { Send, SlidersHorizontal } from 'lucide-react';
import { queryRepo } from '../api/client';
import AnswerCard, { AnswerSkeleton } from './AnswerCard';
import './ChatInterface.css';

const SUGGESTIONS = [
  'What does this project do?',
  'Explain the folder structure',
  'What technologies are used?',
  'How does authentication work?',
  'What are the main API endpoints?',
  'Explain the overall architecture',
];

export default function ChatInterface({ repoId, repoName, totalChunks }) {
  const bottomRef = useRef(null);
  const inputRef  = useRef(null);

  const [messages, setMessages] = useState([]);
  const [input, setInput]       = useState('');
  const [loading, setLoading]   = useState(false);
  const [filters, setFilters]   = useState({ file_extension: '', path_contains: '' });
  const [showFilters, setShowFilters] = useState(false);

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages, loading]);
  useEffect(() => { inputRef.current?.focus(); }, []);

  const send = async (override) => {
    const q = (override || input).trim();
    if (!q || loading) return;
    setMessages(p => [...p, { role: 'user', content: q }]);
    setInput('');
    setLoading(true);

    try {
      const res = await queryRepo({
        repo_id: repoId, question: q,
        filters: {
          ...(filters.file_extension ? { file_extension: filters.file_extension } : {}),
          ...(filters.path_contains  ? { path_contains:  filters.path_contains  } : {}),
        },
      });
      setMessages(p => [...p, { role: 'assistant', data: res.data }]);
    } catch (err) {
      const msg = err.response?.data?.detail || 'Failed to get an answer. Please try again.';
      setMessages(p => [...p, { role: 'assistant', data: { answer: msg, code_snippet: null, sources: [], total_chunks_searched: 0, confidence: 0 }, isError: true }]);
    } finally {
      setLoading(false);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  };

  const onKey = e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(); }
  };

  return (
    <div className="chat-container">

      {/* ── Header ──────────────────────────────────────────── */}
      <header className="chat-header">
        {/* Repo info */}
        <div className="chat-header-info">
          <div className="chat-header-icon-wrap">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>
            </svg>
          </div>
          <div>
            <div className="chat-header-title">
              {repoName || repoId}
            </div>
            <div className="chat-header-subtitle">
              <span className="chat-header-id">
                #{repoId?.slice(0, 8)}
              </span>
              {totalChunks > 0 && (
                <span className="chat-header-chunks">{totalChunks} chunks</span>
              )}
              <span className="chat-header-status">
                <span className="chat-header-status-dot" />
                Ready
              </span>
            </div>
          </div>
        </div>

        {/* Filter toggle */}
        <button
          onClick={() => setShowFilters(f => !f)}
          className={`chat-filter-toggle ${showFilters ? 'active' : ''}`}
        >
          <SlidersHorizontal size={13} strokeWidth={2} />
          Filters
        </button>
      </header>

      {/* ── Filter bar ──────────────────────────────────────── */}
      {showFilters && (
        <div className="chat-filter-bar anim-fade-in">
          <span className="chat-filter-label">Filter by:</span>
          <select value={filters.file_extension}
                  onChange={e => setFilters(f => ({ ...f, file_extension: e.target.value }))}
                  className="chat-input-base chat-filter-select">
            <option value="">All file types</option>
            {['.py', '.js', '.ts', '.jsx', '.tsx', '.md', '.json', '.yaml'].map(e =>
              <option key={e} value={e}>{e}</option>
            )}
          </select>
          <input type="text" placeholder="Path contains…"
                 value={filters.path_contains}
                 onChange={e => setFilters(f => ({ ...f, path_contains: e.target.value }))}
                 className="chat-input-base chat-filter-input"
          />
          {(filters.file_extension || filters.path_contains) && (
            <button onClick={() => setFilters({ file_extension: '', path_contains: '' })}
                    className="chat-filter-clear">
              Clear
            </button>
          )}
        </div>
      )}

      {/* ── Messages ────────────────────────────────────────── */}
      <div className="chat-messages">

        {/* Empty state */}
        {messages.length === 0 && !loading && (
          <div className="chat-empty-state anim-fade-in">
            <div className="chat-empty-icon anim-float">
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>
              </svg>
            </div>
            <h2 className="chat-empty-title">
              Ask your first question
            </h2>
            <p className="chat-empty-desc">
              Ask about architecture, APIs, folder structure, technologies, or specific implementation details.
            </p>
            <div className="chat-empty-suggestions">
              {SUGGESTIONS.map((s, i) => (
                <button key={i} onClick={() => { setInput(s); inputRef.current?.focus(); }}
                        className="chat-suggestion-btn"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Message list */}
        <div className="chat-message-list">
          {messages.map((msg, idx) => (
            <div key={idx} className={`chat-message-item role-${msg.role} anim-fade-in`}>
              {/* Avatar */}
              <div className="chat-message-avatar">
                {msg.role === 'user' ? 'U' : (
                  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <path d="M12 3c-4.97 0-9 4.03-9 9s4.03 9 9 9c.83 0 1.5-.67 1.5-1.5 0-.39-.15-.74-.39-1.01-.23-.26-.38-.61-.38-.99 0-.83.67-1.5 1.5-1.5H16c2.76 0 5-2.24 5-5 0-4.42-4.03-8-9-8z"/>
                  </svg>
                )}
              </div>

              {/* Content */}
              <div className="chat-message-content">
                {msg.role === 'user' ? (
                  <div className="chat-user-bubble">
                    {msg.content}
                  </div>
                ) : (
                  <AnswerCard
                    answer={msg.data.answer}
                    codeSnippet={msg.data.code_snippet}
                    sources={msg.data.sources}
                    totalChunksSearched={msg.data.total_chunks_searched}
                    confidence={msg.data.confidence}
                  />
                )}
              </div>
            </div>
          ))}

          {/* Skeleton while loading */}
          {loading && (
            <div className="chat-message-item role-assistant anim-fade-in">
              <div className="chat-loading-avatar">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                  <path d="M12 3c-4.97 0-9 4.03-9 9s4.03 9 9 9c.83 0 1.5-.67 1.5-1.5 0-.39-.15-.74-.39-1.01-.23-.26-.38-.61-.38-.99 0-.83.67-1.5 1.5-1.5H16c2.76 0 5-2.24 5-5 0-4.42-4.03-8-9-8z"/>
                </svg>
              </div>
              <div className="chat-loading-body-wrap"><AnswerSkeleton /></div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>
      </div>

      {/* ── Input bar ───────────────────────────────────────── */}
      <div className="chat-input-area">
        <div className="chat-input-wrap">
          <div className="chat-input-field-container">
            <input
              ref={inputRef}
              type="text"
              placeholder="Ask about architecture, APIs, implementation…"
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={onKey}
              disabled={loading}
              className="chat-input-field"
            />
            <kbd className="chat-kbd-shortcut">
              ↵
            </kbd>
          </div>
          <button
            onClick={() => send()}
            disabled={loading || !input.trim()}
            className="chat-send-btn"
          >
            <Send size={15} strokeWidth={2} />
          </button>
        </div>
        <p className="chat-footer-note">
          AI can make mistakes. Verify important information in the source files.
        </p>
      </div>
    </div>
  );
}

