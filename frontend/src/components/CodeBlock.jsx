import { useState } from 'react';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import './CodeBlock.css';

export default function CodeBlock({ code, language, filePath }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try { await navigator.clipboard.writeText(code); setCopied(true); setTimeout(() => setCopied(false), 2000); }
    catch { /* silent */ }
  };

  const langMap = { javascript:'javascript', typescript:'typescript', python:'python', jsx:'jsx', tsx:'tsx', json:'json', css:'css', html:'html', markdown:'markdown', yaml:'yaml', rust:'rust', go:'go', java:'java', cpp:'cpp', c:'c', ruby:'ruby', bash:'bash', shell:'bash', sh:'bash', text:'text' };
  const lang = langMap[language?.toLowerCase()] || 'text';

  return (
    <div className="code-block-container">
      {/* Header */}
      <div className="code-block-header">
        <div className="code-block-header-left">
          <div className="code-block-dots">
            {['red', 'yellow', 'green'].map(color => (
              <div key={color} className={`code-block-dot code-block-dot-${color}`} />
            ))}
          </div>
          <span className="code-block-title">
            {filePath || lang}
          </span>
        </div>
        <button
          onClick={copy}
          className={`code-block-copy-btn ${copied ? 'copied' : ''}`}
        >
          {copied ? '✓ Copied' : 'Copy'}
        </button>
      </div>

      {/* Code */}
      <SyntaxHighlighter
        language={lang}
        style={vscDarkPlus}
        showLineNumbers
        customStyle={{}}
        lineNumberStyle={{}}
        className="code-block-syntax"
        lineNumberClassName="code-block-line-number"
      >
        {code}
      </SyntaxHighlighter>
    </div>
  );
}

