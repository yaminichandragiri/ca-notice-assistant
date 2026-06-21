import { useState, useRef, useCallback } from 'react';
import './UploadZone.css';

export default function UploadZone({ onUploadComplete, isUploading, setIsUploading }) {
  const [dragOver, setDragOver] = useState(false);
  const [fileName, setFileName] = useState('');
  const [error, setError] = useState('');
  const fileInputRef = useRef(null);

  const handleFile = useCallback(async (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files are accepted.');
      return;
    }
    if (file.size > 50 * 1024 * 1024) {
      setError('File too large. Maximum size is 50 MB.');
      return;
    }

    setError('');
    setFileName(file.name);
    setIsUploading(true);

    try {
      const { uploadNotice } = await import('../api');
      const result = await uploadNotice(file);
      onUploadComplete(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setIsUploading(false);
    }
  }, [onUploadComplete, setIsUploading]);

  const onDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(true);
  };
  const onDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(false);
  };
  const onDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(false);
    if (e.dataTransfer.files?.length) handleFile(e.dataTransfer.files[0]);
  };
  const onClick = () => fileInputRef.current?.click();
  const onFileChange = (e) => {
    if (e.target.files?.length) handleFile(e.target.files[0]);
    e.target.value = '';
  };

  return (
    <div className="upload-section animate-fade-in-up" id="upload-section">
      <div
        className={`upload-zone ${dragOver ? 'upload-zone--drag' : ''} ${isUploading ? 'upload-zone--loading' : ''}`}
        onClick={onClick}
        onDragOver={onDragOver}
        onDragLeave={onDragLeave}
        onDrop={onDrop}
        role="button"
        tabIndex={0}
        aria-label="Upload PDF notice"
        onKeyDown={(e) => e.key === 'Enter' && onClick()}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          onChange={onFileChange}
          className="upload-zone__input"
          id="file-input"
          aria-hidden="true"
        />

        {isUploading ? (
          <div className="upload-zone__loading">
            <div className="upload-zone__spinner" />
            <p className="upload-zone__text">Processing {fileName}...</p>
            <p className="upload-zone__hint">Extracting text & masking PII</p>
          </div>
        ) : (
          <>
            <div className="upload-zone__icon">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                <polyline points="14 2 14 8 20 8"/>
                <line x1="12" y1="18" x2="12" y2="12"/>
                <polyline points="9 15 12 12 15 15"/>
              </svg>
            </div>
            <p className="upload-zone__text">
              Drop a GST or IT notice PDF here
            </p>
            <p className="upload-zone__hint">
              or click to browse · Max 50 MB
            </p>
          </>
        )}
      </div>

      {error && (
        <div className="upload-zone__error animate-fade-in" role="alert">
          <span>⚠️</span> {error}
        </div>
      )}
    </div>
  );
}
