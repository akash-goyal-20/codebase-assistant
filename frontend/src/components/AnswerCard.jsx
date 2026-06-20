import { useState, useRef, useEffect } from 'react';
import { BookOpen, BarChart2 } from 'lucide-react';
import CodeBlock from './CodeBlock';
import SourceBadge from './SourceBadge';
import SourceViewer from './SourceViewer';
import './AnswerCard.css';

// ── Markdown renderer ──────────────────────────────────────────
function renderAnswer(text) {
  if (!text) return null;
  const lines = text.split('\n');
  const result = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Section header: **Title** on its own line
    if (/^\*\*[^*]+\*\*$/.test(line)) {
      const heading = line.replace(/\*\*/g, '');
      result.push(
        <div key={i} className="answer-section-header">
          <div className="answer-section-header-bar" />
          <span className="answer-section-header-text">
            {heading}
          </span>
        </div>
      );
      i++; continue;
    }

    // Bullet
    if (/^[-*] /.test(line)) {
      let html = line.replace(/^[-*] /, '')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/`([^`]+)`/g, '<code>$1</code>');
      result.push(
        <div key={i} className="answer-bullet-row">
          <span className="answer-bullet-dot" />
          <p className="answer-bullet-text"
             dangerouslySetInnerHTML={{ __html: html }} />
        </div>
      );
      i++; continue;
    }

    // Empty line
    if (!line.trim()) {
      result.push(<div key={i} className="answer-spacer" />);
      i++; continue;
    }

    // Regular paragraph
    let html = line
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');
    result.push(
      <p key={i} className="answer-paragraph"
         dangerouslySetInnerHTML={{ __html: html }} />
    );
    i++;
  }
  return result;
}

// ── Skeleton ───────────────────────────────────────────────────
export function AnswerSkeleton() {
  return (
    <div className="skeleton-container">
      <div className="skeleton-text-block">
        <div className="skeleton skeleton-line-1" />
        <div className="skeleton skeleton-line-2" />
        <div className="skeleton skeleton-line-3" />
        <div className="skeleton skeleton-line-4" />
      </div>
      <div className="skeleton skeleton-code-block" />
      <div className="skeleton-badges-row">
        <div className="skeleton skeleton-badge-1" />
        <div className="skeleton skeleton-badge-2" />
        <div className="skeleton skeleton-badge-3" />
      </div>
    </div>
  );
}

// ── Main component ─────────────────────────────────────────────
export default function AnswerCard({ answer, codeSnippet, sources, totalChunksSearched, confidence }) {
  const [viewing, setViewing] = useState(null);

  const pct = Math.round((confidence || 0) * 100);
  const colorClass = pct >= 80 ? 'green' : pct >= 55 ? 'yellow' : 'muted';

  const fillRef = useRef(null);

  useEffect(() => {
    if (fillRef.current && pct > 0) {
      fillRef.current.style.width = `${pct}%`;
    }
  }, [pct]);

  return (
    <>
      <div className="anim-fade-in answer-card-container">
        {/* ── Answer body ── */}
        <div className="answer-body prose-answer">
          {renderAnswer(answer)}
        </div>

        {/* ── Code snippet ── */}
        {codeSnippet && (
          <div className="answer-code-snippet-wrap">
            <CodeBlock code={codeSnippet} language="python" />
          </div>
        )}

        {/* ── Sources footer ── */}
        {sources && sources.length > 0 && (
          <div className="answer-sources-footer">
            {/* Header row */}
            <div className="answer-sources-header">
              <span className="answer-sources-title">
                <BookOpen size={11} strokeWidth={2} />
                Sources
                {totalChunksSearched > 0 && <span className="answer-sources-title-searched">· {totalChunksSearched} searched</span>}
              </span>

              {pct > 0 && (
                <div className="answer-confidence-wrap">
                  <BarChart2 size={11} color="var(--text-muted)" strokeWidth={2} />
                  <div className="answer-confidence-bar">
                    <div ref={fillRef} className={`answer-confidence-bar-fill confidence-bg-${colorClass}`} />
                  </div>
                  <span className={`answer-confidence-text confidence-${colorClass}`}>{pct}%</span>
                </div>
              )}
            </div>

            {/* Badges */}
            <div className="answer-badges-container">
              {sources.map((src, idx) => (
                <SourceBadge key={idx}
                  filePath={src.file_path}
                  startLine={src.start_line}
                  endLine={src.end_line}
                  functionName={src.function_name}
                  relevanceScore={src.relevance_score}
                  onClick={() => setViewing(src)}
                />
              ))}
            </div>
          </div>
        )}
      </div>

      <SourceViewer source={viewing} onClose={() => setViewing(null)} />
    </>
  );
}

