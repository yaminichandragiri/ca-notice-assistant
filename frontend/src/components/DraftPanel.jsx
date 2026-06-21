import StatusBadge from './StatusBadge';
import './DraftPanel.css';

export default function DraftPanel({ notice, onUpdateStatus }) {
  if (!notice || !notice.draft_response) return null;

  const { draft } = notice.draft_response;
  // If the backend returned it nested or flat, handle both
  const draftData = draft || notice.draft_response;

  return (
    <div className="draft-panel animate-fade-in-up">
      <div className="panel-header">
        <div>
          <h2>Draft Response</h2>
          <p className="panel-subtitle">AI-generated reply</p>
        </div>
        <StatusBadge status={notice.status} />
      </div>

      <div className="draft-warning">
        <span className="draft-warning__icon">⚠️</span>
        <p>{draftData.disclaimer}</p>
      </div>

      <div className="draft-grid">
        <div className="draft-meta-card">
          <h3>Legal References Cited</h3>
          <ul className="meta-list">
            {draftData.legal_references?.length > 0 ? (
              draftData.legal_references.map((ref, i) => <li key={i}>{ref}</li>)
            ) : (
              <li className="text-muted">None explicitly cited</li>
            )}
          </ul>
        </div>
        <div className="draft-meta-card">
          <h3>Points Addressed</h3>
          <ul className="meta-list">
            {draftData.points_addressed?.length > 0 ? (
              draftData.points_addressed.map((pt, i) => <li key={i}>{pt}</li>)
            ) : (
              <li className="text-muted">General response</li>
            )}
          </ul>
        </div>
      </div>

      <div className="draft-editor">
        <div className="draft-editor__header">
          <span>Letter Preview</span>
          <button 
            className="btn-text"
            onClick={() => navigator.clipboard.writeText(draftData.response_text)}
          >
            📋 Copy text
          </button>
        </div>
        <textarea 
          className="draft-editor__textarea" 
          defaultValue={draftData.response_text}
          readOnly
        />
      </div>

      <div className="panel-actions draft-actions">
        {notice.status === 'drafted' && (
          <button 
            className="btn btn--secondary"
            onClick={() => onUpdateStatus('reviewed')}
          >
            Mark as Reviewed
          </button>
        )}
        {(notice.status === 'drafted' || notice.status === 'reviewed') && (
          <button 
            className="btn btn--primary"
            onClick={() => onUpdateStatus('approved')}
          >
            Approve & Finalise
          </button>
        )}
      </div>
    </div>
  );
}
