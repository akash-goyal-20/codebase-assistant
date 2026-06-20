import { FileCode, FileText, FileJson, Globe, Settings, Lock } from 'lucide-react';
import './SourceBadge.css';

const EXT_ICONS = {
  py:   { Icon: FileCode, color: '#3b82f6' },
  js:   { Icon: FileCode, color: '#f59e0b' },
  jsx:  { Icon: FileCode, color: '#38bdf8' },
  ts:   { Icon: FileCode, color: '#3b82f6' },
  tsx:  { Icon: FileCode, color: '#38bdf8' },
  json: { Icon: FileJson, color: '#22c55e' },
  md:   { Icon: FileText, color: '#a78bfa' },
  html: { Icon: Globe,    color: '#f97316' },
  css:  { Icon: FileCode, color: '#818cf8' },
  yaml: { Icon: Settings, color: '#94a3b8' },
  yml:  { Icon: Settings, color: '#94a3b8' },
  env:  { Icon: Lock,     color: '#f59e0b' },
};

export default function SourceBadge({ filePath, startLine, endLine, functionName, relevanceScore, onClick }) {
  const pct = Math.round((relevanceScore || 0) * 100);

  const pctClass = relevanceScore >= 0.85 ? 'score-green'  :
                   relevanceScore >= 0.65 ? 'score-yellow' :
                                            'score-muted';

  const ext = (filePath || '').split('.').pop()?.toLowerCase();
  const { Icon, color } = EXT_ICONS[ext] || { Icon: FileText, color: 'var(--text-muted)' };

  const fileName = filePath.split('/').pop();
  const dir      = filePath.split('/').slice(0, -1).join('/');

  return (
    <button
      onClick={onClick}
      className="source-badge-btn"
    >
      <Icon size={13} color={color} strokeWidth={1.75} className="source-badge-icon" />

      <span className="badge-info">
        <span className="badge-filename">
          {fileName}
        </span>
        {dir && (
          <span className="badge-dir">
            {dir}/
          </span>
        )}
      </span>

      {functionName && (
        <span className="badge-fn-tag">
          fn
        </span>
      )}

      <span className={`badge-pct ${pctClass}`}>
        {pct}%
      </span>
    </button>
  );
}

