import { X, FileCode, Hash, Braces, BarChart2 } from 'lucide-react';
import CodeBlock from './CodeBlock';
import './SourceViewer.css';

export default function SourceViewer({ source, onClose }) {
  if (!source) return null;

  const pct = Math.round((source.relevance_score || 0) * 100);
  const relevanceClass = pct >= 85 ? 'relevance-green' : pct >= 65 ? 'relevance-yellow' : 'relevance-muted';

  const META = [
    { Icon: FileCode,  label: 'File',      value: source.file_path,                                     mono: true },
    { Icon: Hash,      label: 'Lines',     value: `${source.start_line} – ${source.end_line}`,           mono: true },
    source.function_name && { Icon: Braces, label: 'Function', value: source.function_name + '()',       mono: true },
    { Icon: BarChart2, label: 'Relevance', value: `${pct}%`,                                             isRelevance: true },
  ].filter(Boolean);

  return (
    <>
      {/* Backdrop */}
      <div
        className="viewer-backdrop anim-fade-in"
        onClick={onClose}
      />

      {/* Panel */}
      <aside
        className="viewer-panel anim-slide-right"
      >
        {/* Header */}
        <div className="viewer-header">
          <div className="viewer-header-info">
            <div className="viewer-header-title">
              {source.file_path}
            </div>
            <div className="viewer-header-tags">
              <span className="viewer-tag tag-muted">
                <Hash size={11} strokeWidth={2} />
                Lines {source.start_line}–{source.end_line}
              </span>
              {source.function_name && (
                <span className="viewer-tag tag-secondary">
                  <Braces size={11} strokeWidth={2} />
                  {source.function_name}()
                </span>
              )}
              {source.language && (
                <span className="viewer-tag tag-muted">{source.language}</span>
              )}
              <span className={`viewer-match-pct ${relevanceClass}`}>
                {pct}% match
              </span>
            </div>
          </div>

          <button
            onClick={onClose}
            className="viewer-close-btn"
          >
            <X size={14} strokeWidth={2.5} />
          </button>
        </div>

        {/* Scrollable body */}
        <div className="viewer-body">
          {source.content ? (
            <CodeBlock code={source.content} language={source.language || 'text'} filePath={source.file_path} />
          ) : (
            <div className="viewer-unavailable">
              <div className="viewer-unavailable-icon-wrap">
                <FileCode size={22} strokeWidth={1.5} />
              </div>
              <p className="viewer-unavailable-title">Source preview unavailable</p>
              <p className="viewer-unavailable-desc">{source.file_path} · {source.start_line}–{source.end_line}</p>
            </div>
          )}

          {/* Metadata */}
          <div className="viewer-metadata-box">
            <div className="viewer-metadata-title">
              Metadata
            </div>
            <div className="viewer-metadata-grid">
              {META.map(({ Icon, label, value, mono, isRelevance }, i) => (
                <div key={i} className="viewer-metadata-item">
                  <Icon size={12} color="var(--text-muted)" strokeWidth={2} className="viewer-metadata-icon" />
                  <div>
                    <div className="viewer-metadata-label">{label}</div>
                    <div className={`viewer-metadata-value ${mono ? 'font-mono' : ''} ${isRelevance ? relevanceClass : ''}`}>
                      {value}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
