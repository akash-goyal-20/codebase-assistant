import { useNavigate, useLocation } from 'react-router-dom';
import ThemeToggle from './ThemeToggle';
import './Navbar.css';

// Minimal inline Lucide-style icons (no extra dep needed — lucide-react already installed)
import {
  GitBranch, Zap, ArrowRight
} from 'lucide-react';

export default function Navbar({ rightContent }) {
  const navigate = useNavigate();
  const location = useLocation();
  const isLanding = location.pathname === '/';

  return (
    <header className="navbar-header">
      {/* Inner container — consistent max-width */}
      <div className="navbar-container">
        {/* Logo */}
        <button
          onClick={() => navigate('/')}
          className="logo-btn"
        >
          <div className="logo-icon-wrap">
            <GitBranch size={14} color="#fff" strokeWidth={2.5} />
          </div>
          <span className="logo-text">
            Codebase<span className="logo-highlight">AI</span>
          </span>
        </button>

        {/* Center nav links — landing only */}
        {isLanding && (
          <nav className="nav-links">
            {[
              { label: 'How it works', href: '#how-it-works' },
              { label: 'Features',     href: '#features' },
            ].map(link => (
              <a
                key={link.label}
                href={link.href}
                className="nav-link"
              >
                {link.label}
              </a>
            ))}
          </nav>
        )}

        {/* Right slot */}
        <div className="nav-right">
          {rightContent}
          <ThemeToggle size="sm" />
          {isLanding && (
            <button
              onClick={() => navigate('/app')}
              className="btn-get-started"
            >
              Get started
              <ArrowRight size={13} strokeWidth={2.5} />
            </button>
          )}
        </div>
      </div>
    </header>
  );
}

