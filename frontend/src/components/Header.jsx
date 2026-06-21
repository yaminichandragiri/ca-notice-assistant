import { useState, useEffect } from 'react';
import { checkHealth } from '../api';
import './Header.css';

export default function Header() {
  const [health, setHealth] = useState(null);

  useEffect(() => {
    checkHealth()
      .then(setHealth)
      .catch(() => setHealth({ status: 'error', ollama_reachable: false, model_available: false }));

    const interval = setInterval(() => {
      checkHealth()
        .then(setHealth)
        .catch(() => setHealth({ status: 'error', ollama_reachable: false, model_available: false }));
    }, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="header" id="app-header">
      <div className="header__inner">
        <div className="header__brand">
          <div className="header__logo">
            <span className="header__logo-icon">📋</span>
          </div>
          <div>
            <h1 className="header__title">CA Notice Assistant</h1>
            <p className="header__subtitle">AI-powered GST & IT notice analysis · 100% local</p>
          </div>
        </div>

        <div className="header__status">
          {health && (
            <>
              <div className={`status-dot ${health.ollama_reachable ? 'status-dot--ok' : 'status-dot--error'}`}
                   title={health.ollama_reachable ? 'Ollama connected' : 'Ollama unreachable'}>
                <span className="status-dot__label">
                  {health.ollama_reachable ? 'Ollama ✓' : 'Ollama ✗'}
                </span>
              </div>
              <div className={`status-dot ${health.model_available ? 'status-dot--ok' : 'status-dot--warn'}`}
                   title={health.model_available ? 'Model ready' : 'Model not loaded'}>
                <span className="status-dot__label">
                  {health.model_available ? 'Gemma 3 ✓' : 'Model ✗'}
                </span>
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
