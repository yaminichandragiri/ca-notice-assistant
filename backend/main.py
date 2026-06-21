"""
CA Notice Assistant — FastAPI entry point.

Run with:
    cd ca-notice
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from backend.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION
from backend.engine.gemma import check_ollama_health
from backend.models.schemas import HealthCheck
from backend.routers import notices

# ── Logging setup ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

# ── FastAPI app ───────────────────────────────────────────────────────
app = FastAPI(
    title=APP_TITLE,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS (allow React frontend later) ────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Include routers ──────────────────────────────────────────────────
app.include_router(notices.router, prefix="/api/notices", tags=["Notices"])


# ── Root & health ────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    """Landing page with quick test UI."""
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CA Notice Assistant</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
            background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
            color: #e0e0e0;
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .container {
            max-width: 720px;
            width: 90%;
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 20px;
            padding: 48px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        }
        h1 {
            font-size: 2rem;
            background: linear-gradient(90deg, #667eea, #764ba2);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 8px;
        }
        .subtitle { color: #999; margin-bottom: 32px; font-size: 0.95rem; }
        .upload-zone {
            border: 2px dashed rgba(102, 126, 234, 0.4);
            border-radius: 12px;
            padding: 40px;
            text-align: center;
            transition: all 0.3s;
            cursor: pointer;
            margin-bottom: 24px;
        }
        .upload-zone:hover, .upload-zone.drag-over {
            border-color: #667eea;
            background: rgba(102, 126, 234, 0.08);
        }
        .upload-zone input { display: none; }
        .upload-zone .icon { font-size: 2.5rem; margin-bottom: 12px; }
        .btn {
            display: inline-block;
            padding: 12px 28px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 0.95rem;
            font-weight: 600;
            transition: transform 0.2s, box-shadow 0.2s;
            margin: 4px;
        }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 4px 20px rgba(102, 126, 234, 0.4); }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
        .btn-secondary { background: rgba(255,255,255,0.1); }
        .status {
            margin-top: 20px;
            padding: 16px;
            border-radius: 8px;
            background: rgba(0,0,0,0.2);
            font-family: 'Cascadia Code', 'Fira Code', monospace;
            font-size: 0.85rem;
            white-space: pre-wrap;
            max-height: 400px;
            overflow-y: auto;
            display: none;
            line-height: 1.6;
        }
        .status.visible { display: block; }
        .badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
            margin-left: 8px;
        }
        .badge-success { background: rgba(72, 199, 142, 0.2); color: #48c78e; }
        .badge-error { background: rgba(255, 99, 71, 0.2); color: #ff6347; }
        .badge-loading { background: rgba(255, 193, 7, 0.2); color: #ffc107; }
        .links { margin-top: 24px; }
        .links a {
            color: #667eea;
            text-decoration: none;
            margin-right: 16px;
            font-size: 0.9rem;
        }
        .links a:hover { text-decoration: underline; }
        .spinner {
            display: inline-block;
            width: 16px; height: 16px;
            border: 2px solid rgba(255,255,255,0.3);
            border-top-color: #667eea;
            border-radius: 50%;
            animation: spin 0.8s linear infinite;
            vertical-align: middle;
            margin-right: 8px;
        }
        @keyframes spin { to { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <h1>📋 CA Notice Assistant</h1>
        <p class="subtitle">
            Upload a GST or Income Tax notice PDF → AI analyses it → generates a draft response.
            <br>100% local. No data leaves your server.
        </p>

        <div class="upload-zone" id="dropZone" onclick="document.getElementById('fileInput').click()">
            <div class="icon">📄</div>
            <p>Drop a notice PDF here or click to browse</p>
            <input type="file" id="fileInput" accept=".pdf">
        </div>

        <div id="actions" style="display:none;">
            <button class="btn" id="analyseBtn" onclick="analyseNotice()">🔍 Analyse Notice</button>
            <button class="btn btn-secondary" id="draftBtn" onclick="draftReply()" disabled>📝 Generate Draft</button>
        </div>

        <div class="status" id="output"></div>

        <div class="links">
            <a href="/docs">📚 API Docs (Swagger)</a>
            <a href="/redoc">📖 API Docs (ReDoc)</a>
            <a href="/health">💚 Health Check</a>
        </div>
    </div>

    <script>
        let currentNoticeId = null;
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const output = document.getElementById('output');
        const actions = document.getElementById('actions');
        const analyseBtn = document.getElementById('analyseBtn');
        const draftBtn = document.getElementById('draftBtn');

        // Drag & drop
        dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
        dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
        dropZone.addEventListener('drop', e => {
            e.preventDefault();
            dropZone.classList.remove('drag-over');
            if (e.dataTransfer.files.length) uploadFile(e.dataTransfer.files[0]);
        });
        fileInput.addEventListener('change', () => { if (fileInput.files.length) uploadFile(fileInput.files[0]); });

        function log(msg, type = 'info') {
            output.classList.add('visible');
            const colors = { info: '#e0e0e0', success: '#48c78e', error: '#ff6347', loading: '#ffc107' };
            output.innerHTML += `<span style="color:${colors[type]}">${msg}</span>\\n`;
            output.scrollTop = output.scrollHeight;
        }

        async function uploadFile(file) {
            output.innerHTML = '';
            actions.style.display = 'none';
            log('⏳ Uploading ' + file.name + '...', 'loading');

            const form = new FormData();
            form.append('file', file);

            try {
                const res = await fetch('/api/notices/upload', { method: 'POST', body: form });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Upload failed');

                currentNoticeId = data.id;
                log('✅ ' + data.message, 'success');
                log('   Notice ID: ' + data.id);
                actions.style.display = 'block';
                analyseBtn.disabled = false;
                draftBtn.disabled = true;
            } catch (err) {
                log('❌ ' + err.message, 'error');
            }
        }

        async function analyseNotice() {
            if (!currentNoticeId) return;
            analyseBtn.disabled = true;
            analyseBtn.innerHTML = '<span class="spinner"></span> Analysing...';
            log('\\n🔍 Analysing notice with Gemma 3 4B...', 'loading');

            try {
                const res = await fetch(`/api/notices/${currentNoticeId}/analyse`, { method: 'POST' });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Analysis failed');

                const a = data.analysis;
                log('✅ Analysis complete!', 'success');
                log('   Type: ' + a.notice_type);
                log('   Sections: ' + (a.sections_cited || []).join(', '));
                log('   Demand: ₹' + (a.demand_amount || 'N/A'));
                log('   Deadline: ' + (a.response_deadline || 'N/A'));
                log('   Urgency: ' + a.urgency);
                log('   Summary: ' + a.summary);
                draftBtn.disabled = false;
            } catch (err) {
                log('❌ ' + err.message, 'error');
            } finally {
                analyseBtn.disabled = false;
                analyseBtn.innerHTML = '🔍 Analyse Notice';
            }
        }

        async function draftReply() {
            if (!currentNoticeId) return;
            draftBtn.disabled = true;
            draftBtn.innerHTML = '<span class="spinner"></span> Drafting...';
            log('\\n📝 Generating draft response...', 'loading');

            try {
                const res = await fetch(`/api/notices/${currentNoticeId}/draft`, { method: 'POST' });
                const data = await res.json();
                if (!res.ok) throw new Error(data.detail || 'Draft failed');

                log('✅ Draft generated!', 'success');
                log('\\n--- DRAFT RESPONSE ---\\n');
                log(data.draft.response_text);
                log('\\n--- END DRAFT ---');
                log('\\n⚠️ ' + data.draft.disclaimer, 'error');
            } catch (err) {
                log('❌ ' + err.message, 'error');
            } finally {
                draftBtn.disabled = false;
                draftBtn.innerHTML = '📝 Generate Draft';
            }
        }
    </script>
</body>
</html>
"""


@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Check API, Ollama, and model availability."""
    ollama_ok, model_ok = check_ollama_health()
    return HealthCheck(
        status="healthy",
        ollama_reachable=ollama_ok,
        model_available=model_ok,
        version=APP_VERSION,
    )


@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("  %s v%s", APP_TITLE, APP_VERSION)
    logger.info("  Docs: http://localhost:8000/docs")
    logger.info("  Health: http://localhost:8000/health")
    logger.info("=" * 60)

    ollama_ok, model_ok = check_ollama_health()
    if ollama_ok:
        logger.info("✅ Ollama is reachable")
        if model_ok:
            logger.info("✅ Model is available")
        else:
            logger.warning("⚠️  Model not found. Run: ollama pull gemma3:4b")
    else:
        logger.warning("⚠️  Ollama is not reachable. Start it with: ollama serve")
