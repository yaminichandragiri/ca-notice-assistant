import { useState, useEffect, useCallback } from 'react';
import Header from './components/Header';
import UploadZone from './components/UploadZone';
import NoticeList from './components/NoticeList';
import AnalysisPanel from './components/AnalysisPanel';
import DraftPanel from './components/DraftPanel';
import { listNotices, analyseNotice, draftResponse, updateStatus, deleteNotice } from './api';
import './App.css';

export default function App() {
  const [notices, setNotices] = useState([]);
  const [activeNotice, setActiveNotice] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [isAnalysing, setIsAnalysing] = useState(false);
  const [isDrafting, setIsDrafting] = useState(false);
  const [error, setError] = useState(null);

  const showError = (msg) => {
    setError(msg);
    setTimeout(() => setError(null), 5000);
  };

  // Fetch notices on mount
  const fetchNotices = useCallback(async () => {
    try {
      const data = await listNotices();
      setNotices(data);
      
      // Update active notice if it exists in the new list, but KEEP full data
      setActiveNotice(prev => {
        if (!prev) return null;
        const exists = data.find(n => n.id === prev.id);
        return exists ? prev : null;
      });
    } catch (err) {
      console.error("Failed to fetch notices:", err);
    }
  }, []);

  useEffect(() => {
    fetchNotices();
  }, [fetchNotices]);

  // Handlers
  const handleUploadComplete = async (uploadRes) => {
    await fetchNotices();
    // After fetch, set the newly uploaded notice as active
    try {
      const { getNotice } = await import('./api');
      const newNotice = await getNotice(uploadRes.id);
      setActiveNotice(newNotice);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSelectNotice = async (id) => {
    try {
      const { getNotice } = await import('./api');
      const notice = await getNotice(id);
      setActiveNotice(notice);
    } catch (e) {
      console.error(e);
    }
  };

  const handleAnalyse = async () => {
    if (!activeNotice) return;
    setIsAnalysing(true);
    try {
      await analyseNotice(activeNotice.id);
      await handleSelectNotice(activeNotice.id); // refresh full object
      await fetchNotices(); // refresh list
    } catch (e) {
      showError(e.message || "Analysis failed");
    } finally {
      setIsAnalysing(false);
    }
  };

  const handleDraft = async () => {
    if (!activeNotice) return;
    setIsDrafting(true);
    try {
      await draftResponse(activeNotice.id);
      await handleSelectNotice(activeNotice.id);
      await fetchNotices();
    } catch (e) {
      showError(e.message || "Draft generation failed");
    } finally {
      setIsDrafting(false);
    }
  };

  const handleUpdateStatus = async (status) => {
    if (!activeNotice) return;
    try {
      await updateStatus(activeNotice.id, status);
      await handleSelectNotice(activeNotice.id);
      await fetchNotices();
    } catch (e) {
      showError(e.message || "Status update failed");
    }
  };

  const handleDelete = async (id) => {
    try {
      await deleteNotice(id);
      if (activeNotice?.id === id) setActiveNotice(null);
      await fetchNotices();
    } catch (e) {
      showError(e.message || "Failed to delete notice");
    }
  };

  return (
    <>
      <Header />
      
      <main className="app-main">
        {error && (
          <div className="error-toast animate-fade-in-up">
            <span className="error-icon">⚠️</span>
            <span className="error-text">{error}</span>
            <button className="error-close" onClick={() => setError(null)}>✕</button>
          </div>
        )}

        {/* Left Sidebar: Notice List */}
        <aside className="app-sidebar">
          <NoticeList 
            notices={notices} 
            activeNoticeId={activeNotice?.id}
            onSelect={handleSelectNotice}
            onDelete={handleDelete}
          />
        </aside>

        {/* Main Content Area */}
        <section className="app-content">
          {!activeNotice && (
            <div className="welcome-state animate-fade-in-up">
              <UploadZone 
                onUploadComplete={handleUploadComplete}
                isUploading={isUploading}
                setIsUploading={setIsUploading}
              />
              <div className="welcome-text">
                <p>Select a notice from the sidebar or upload a new one to begin.</p>
              </div>
            </div>
          )}

          {activeNotice && (
            <div className="active-notice-view">
              <AnalysisPanel 
                notice={activeNotice} 
                onAnalyse={handleAnalyse}
                onDraft={handleDraft}
                isAnalysing={isAnalysing}
              />

              {/* Show draft panel if draft exists, or show loading if generating */}
              {(activeNotice.draft_response || isDrafting) && (
                isDrafting ? (
                  <div className="draft-loading animate-fade-in">
                    <span className="spinner" /> Generating legal draft...
                  </div>
                ) : (
                  <DraftPanel 
                    notice={activeNotice}
                    onUpdateStatus={handleUpdateStatus}
                  />
                )
              )}
            </div>
          )}
        </section>
      </main>
    </>
  );
}
