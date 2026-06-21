import StatusBadge from './StatusBadge';
import './AnalysisPanel.css';

export default function AnalysisPanel({ notice, onAnalyse, onDraft, isAnalysing }) {
  if (!notice) return null;

  if (notice.status === 'uploaded') {
    return (
      <div className="analysis-panel analysis-panel--empty animate-fade-in">
        <div className="empty-state">
          <div className="empty-state__icon">🔍</div>
          <h3>Ready for Analysis</h3>
          <p>This notice has been uploaded and PII has been masked.</p>
          <button 
            className="btn btn--primary" 
            onClick={onAnalyse}
            disabled={isAnalysing}
          >
            {isAnalysing ? (
              <><span className="spinner" /> Analysing with Gemma 3...</>
            ) : (
              'Analyse Notice'
            )}
          </button>
        </div>
      </div>
    );
  }

  const { analysis } = notice;
  if (!analysis) return null;

  return (
    <div className="analysis-panel animate-fade-in-up">
      <div className="panel-header">
        <div>
          <h2>Notice Analysis</h2>
          <p className="panel-subtitle">{notice.filename}</p>
        </div>
        <StatusBadge status={notice.status} />
      </div>

      <div className="analysis-grid">
        <div className="info-card info-card--primary">
          <span className="info-label">Notice Type</span>
          <span className="info-value text-gradient">{analysis.notice_type}</span>
        </div>
        
        <div className={`info-card urgency--${analysis.urgency.toLowerCase()}`}>
          <span className="info-label">Urgency</span>
          <span className="info-value">{analysis.urgency}</span>
        </div>

        <div className="info-card">
          <span className="info-label">Response Deadline</span>
          <span className="info-value">{analysis.response_deadline || 'Not specified'}</span>
        </div>

        <div className="info-card">
          <span className="info-label">Demand Amount</span>
          <span className="info-value">
            {analysis.demand_amount ? `₹${analysis.demand_amount.toLocaleString()}` : 'N/A'}
          </span>
        </div>
      </div>

      <div className="analysis-section">
        <h3>Summary</h3>
        <p className="summary-text">{analysis.summary}</p>
      </div>

      <div className="analysis-section">
        <h3>Sections Cited</h3>
        <div className="tag-list">
          {analysis.sections_cited.length > 0 ? (
             analysis.sections_cited.map((sec, i) => <span key={i} className="tag">{sec}</span>)
          ) : (
             <span className="text-muted">None specified</span>
          )}
        </div>
      </div>

      <div className="analysis-section">
        <h3>Key Issues</h3>
        <ul className="issue-list">
          {analysis.key_issues.length > 0 ? (
            analysis.key_issues.map((issue, i) => (
              <li key={i}>{issue}</li>
            ))
          ) : (
            <li className="text-muted">No key issues identified</li>
          )}
        </ul>
      </div>

      {(notice.status === 'analysed') && (
        <div className="panel-actions">
          <button className="btn btn--primary btn--glow" onClick={onDraft}>
            Generate Draft Response
          </button>
        </div>
      )}
    </div>
  );
}
