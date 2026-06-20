import { useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import {
  ArrowRight, Layers, FolderTree, Plug, Cpu, Search, BarChart2,
  Github, Package, Scissors, BrainCircuit, Database, Sparkles,
  Code2, BookOpen, Target, Globe,
  Zap, Star, Lock
} from 'lucide-react';
import Navbar from '../components/Navbar';
import './LandingPage.css';

const PIPELINE = [
  { Icon: Github,        label: 'GitHub Repo',  desc: 'Clone or upload',    keyName: 'github' },
  { Icon: Scissors,      label: 'Chunking',     desc: 'AST-aware parsing',  keyName: 'chunking' },
  { Icon: BrainCircuit,  label: 'Embeddings',   desc: 'Vector encoding',    keyName: 'embeddings' },
  { Icon: Database,      label: 'Vector DB',    desc: 'FAISS indexing',     keyName: 'vectordb' },
  { Icon: Sparkles,      label: 'AI Assistant', desc: 'Gemini answers',     keyName: 'assistant' },
];

const FEATURES = [
  { Icon: Layers,    title: 'Architecture Analysis', desc: 'Understand system design, data flow, and component relationships at a glance.' },
  { Icon: FolderTree, title: 'Folder Structure',     desc: 'Clear explanations of project organization, responsibilities, and conventions.' },
  { Icon: Plug,      title: 'API Discovery',         desc: 'Find endpoints, middleware, and auth flows instantly.' },
  { Icon: Cpu,       title: 'Tech Stack Detection',  desc: 'Identify every framework, library, and database used.' },
  { Icon: Search,    title: 'Precise Code Search',   desc: 'Ask implementation questions, get exact file and line references.' },
  { Icon: BarChart2, title: 'Confidence Scores',     desc: 'Every answer includes source relevance scores so you know how confident to be.' },
];

const USERS = [
  { Icon: Code2,    role: 'Software Engineers',       desc: 'Onboard to unfamiliar codebases in minutes.' },
  { Icon: BookOpen, role: 'Students',                 desc: 'Learn from real open-source projects.' },
  { Icon: Target,   role: 'Interview Candidates',     desc: 'Understand a codebase before your technical round.' },
  { Icon: Globe,    role: 'Open Source Contributors', desc: 'Find the right file to edit immediately.' },
];

const PROOF = [
  { Icon: Zap,  label: 'RAG-powered' },
  { Icon: Star, label: 'Gemini 2.5 Flash' },
  { Icon: Lock, label: 'Private & secure' },
];

export default function LandingPage() {
  const navigate = useNavigate();
  useEffect(() => { document.title = 'CodebaseAI — Understand Any Codebase in Seconds'; }, []);

  return (
    <div className="landing-container">
      <Navbar />

      {/* ── Hero — full viewport height ──────────────────────── */}
      <section className="landing-hero">
        {/* Subtle background depth — radial glow blobs */}
        <div aria-hidden className="hero-glow-bg">
          {/* Primary violet glow — top-center */}
          <div className="hero-glow-violet" />
          {/* Blue accent — bottom-right */}
          <div className="hero-glow-blue" />
          {/* Faint bottom-left accent */}
          <div className="hero-glow-faint" />
          {/* Hairline grid overlay — very subtle */}
          <div className="hero-grid-overlay" />
        </div>

        {/* Hero content */}
        <div className="hero-content">
          {/* Status badge */}
          <div className="hero-status-badge-wrap anim-fade-up">
            <span className="hero-status-badge">
              <span className="hero-status-badge-dot" />
              Powered by Gemini AI · FAISS · RAG Pipeline
            </span>
          </div>

          <h1 className="hero-title anim-fade-up d-100">
            Understand any codebase<br />
            <span className="gradient-text">in seconds</span>
          </h1>

          <p className="hero-subtitle anim-fade-up d-200">
            Upload a GitHub repository or ZIP file and chat with an AI that understands architecture, APIs, folder structure, and implementation details.
          </p>

          <div className="hero-actions anim-fade-up d-300">
            <button
              onClick={() => navigate('/app')}
              className="hero-btn-primary"
            >
              Analyze Repository
              <ArrowRight size={15} strokeWidth={2.5} />
            </button>
            <a
              href="#how-it-works"
              className="hero-link-secondary"
            >
              See how it works
            </a>
          </div>

          {/* Proof points */}
          <div className="hero-proof-points anim-fade-up d-400">
            {PROOF.map(({ Icon, label }, i) => (
              <span key={i} className="hero-proof-point">
                <Icon size={13} strokeWidth={2} />
                {label}
              </span>
            ))}
          </div>
        </div>

        {/* Scroll hint — bottom of viewport */}
        <div className="hero-scroll-hint anim-fade-up d-500">
          <span className="hero-scroll-text">Scroll</span>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor"
               strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"
               className="hero-scroll-arrow">
            <path d="M12 5v14M5 12l7 7 7-7"/>
          </svg>
        </div>
      </section>

      {/* ── Pipeline ─────────────────────────────────────────── */}
      <section id="how-it-works" className="landing-section-how-it-works">
        <div className="landing-section-container-960">
          <div className="landing-section-header-centered">
            <p className="section-label">
              How it works
            </p>
            <h2 className="section-title">
              From repository to answers in 5 steps
            </h2>
            <p className="section-desc">
              Our RAG pipeline processes your codebase and makes it queryable with natural language.
            </p>
          </div>

          <div className="pipeline-row">
            {PIPELINE.map(({ Icon, label, desc, keyName }, i) => (
              <div key={i} className="pipeline-item">
                <div className={`pipeline-card pipeline-${keyName}`}>
                  <div className="pipeline-icon-wrap">
                    <Icon size={22} strokeWidth={1.75} />
                  </div>
                  <div>
                    <div className="pipeline-label">{label}</div>
                    <div className="pipeline-desc">{desc}</div>
                  </div>
                  <div className="pipeline-pulse-dot" />
                </div>

                {i < PIPELINE.length - 1 && (
                  <div className={`pipeline-connect-dots connector-${i}`}>
                    {[0, 1, 2].map(d => (
                      <div key={d} className={`pipeline-connect-dot dot-${d}`} />
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Features ─────────────────────────────────────────── */}
      <section id="features" className="landing-section-features">
        <div className="landing-section-container-1040">
          <div className="landing-section-header-centered">
            <p className="section-label">
              Capabilities
            </p>
            <h2 className="section-title">
              Everything you need to understand a codebase
            </h2>
          </div>

          <div className="features-grid">
            {FEATURES.map(({ Icon, title, desc }, i) => (
              <div key={i} className="feature-card">
                <div className="feature-icon-wrap">
                  <Icon size={18} color="var(--primary)" strokeWidth={1.75} />
                </div>
                <h3 className="feature-title">{title}</h3>
                <p className="feature-desc">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Who is it for ────────────────────────────────────── */}
      <section className="landing-section-who-is-it-for">
        <div className="landing-section-container-960">
          <div className="landing-section-header-centered">
            <h2 className="section-title">
              Built for every developer
            </h2>
            <p className="section-desc">
              Whether you're onboarding, learning, or contributing — we've got you covered.
            </p>
          </div>

          <div className="users-grid">
            {USERS.map(({ Icon, role, desc }, i) => (
              <div key={i} className="user-card">
                <div className="user-icon-wrap">
                  <Icon size={16} color="var(--text-secondary)" strokeWidth={1.75} />
                </div>
                <div className="user-role">{role}</div>
                <div className="user-desc">{desc}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA ──────────────────────────────────────────────── */}
      <section className="landing-section-cta">
        <div className="cta-box">
          <div className="cta-icon-wrap">
            <Sparkles size={22} color="#fff" strokeWidth={1.75} />
          </div>
          <h2 className="cta-title">
            Ready to explore your codebase?
          </h2>
          <p className="cta-desc">
            Index a GitHub repository in under 30 seconds and start asking questions.
          </p>
          <button
            onClick={() => navigate('/app')}
            className="cta-btn"
          >
            Analyze Repository
            <ArrowRight size={15} strokeWidth={2.5} />
          </button>
        </div>
      </section>

      {/* ── Footer ───────────────────────────────────────────── */}
      <footer className="landing-footer">
        <div className="footer-logo-row">
          <div className="footer-logo-icon-wrap">
            <Sparkles size={10} color="#fff" strokeWidth={2} />
          </div>
          <span className="footer-logo-text">
            Codebase<span className="logo-highlight">AI</span>
          </span>
        </div>
        <p className="footer-desc">
          Built with React · FastAPI · FAISS · Gemini 2.5 Flash
        </p>
      </footer>
    </div>
  );
}

