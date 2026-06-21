import StatusBadge from './StatusBadge';
import './NoticeList.css';

export default function NoticeList({ notices, activeNoticeId, onSelect, onDelete }) {
  if (!notices || notices.length === 0) {
    return (
      <div className="notice-list-empty animate-fade-in">
        <p>No notices uploaded yet.</p>
      </div>
    );
  }

  return (
    <div className="notice-list">
      <h2 className="notice-list__title">Recent Notices</h2>
      <div className="notice-list__items">
        {notices.map((notice) => (
          <div
            key={notice.id}
            className={`notice-card animate-fade-in-up ${activeNoticeId === notice.id ? 'notice-card--active' : ''}`}
            onClick={() => onSelect(notice.id)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => e.key === 'Enter' && onSelect(notice.id)}
          >
            <div className="notice-card__header">
              <span className="notice-card__filename" title={notice.filename}>
                {notice.filename}
              </span>
              <StatusBadge status={notice.status} />
            </div>
            
            <div className="notice-card__meta">
              <span className="notice-card__date">
                {new Date(notice.uploaded_at).toLocaleDateString()}
              </span>
              {notice.notice_type && (
                <span className="notice-card__type" title={notice.notice_type}>
                  • {notice.notice_type}
                </span>
              )}
            </div>

            {notice.response_deadline && (
              <div className="notice-card__deadline">
                Deadline: <strong>{notice.response_deadline}</strong>
                {notice.urgency && (
                  <span className={`urgency-dot urgency-dot--${notice.urgency.toLowerCase()}`} title={notice.urgency} />
                )}
              </div>
            )}

            <button 
              className="notice-card__delete" 
              onClick={(e) => {
                e.stopPropagation();
                if (window.confirm('Delete this notice?')) {
                  onDelete(notice.id);
                }
              }}
              title="Delete notice"
              aria-label="Delete notice"
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </div>
  );
}
