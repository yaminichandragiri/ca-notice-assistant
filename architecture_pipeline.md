# Functional Architecture Pipeline: CA Notice Assistant

This document outlines the end-to-end data flow and architectural pipeline of the CA Notice Assistant. The system is designed to be **100% local**, ensuring that highly sensitive tax data never leaves your firm's internal servers.

## Pipeline Diagram

```mermaid
graph TD
    %% User Interactions
    User((Chartered<br>Accountant))

    %% Frontend
    subgraph Frontend [React Frontend - Vite]
        UI[Web Interface]
    end

    %% Backend
    subgraph Backend [FastAPI Backend - Python]
        Router[API Router<br>/api/notices]
        Extractor[PDF Extractor<br>PyMuPDF]
        PII[PII Masking Engine<br>Regex]
        GemmaEngine[LLM Engine<br>gemma.py]
    end

    %% Data Storage
    subgraph Storage [Local Persistence]
        DB[(SQLite DB<br>ca_assistant.db)]
        FS[File System<br>/uploads/]
    end

    %% AI Engine
    subgraph AI [Ollama - Local AI]
        LLM{gpt-oss:120b-cloud}
    end

    %% Flow 1: Upload
    User -->|1. Uploads Notice PDF| UI
    UI -->|POST /upload| Router
    Router -->|Save File| FS
    Router -->|Send File| Extractor
    Extractor -->|Extract Raw Text| PII
    PII -->|Mask Sensitive Identifiers<br>PAN, Aadhaar, GSTIN| Router
    Router -->|Save Masked Text| DB

    %% Flow 2: Analysis
    User -->|2. Click 'Analyse'| UI
    UI -->|POST /analyse| Router
    Router -->|Retrieve Masked Text| DB
    Router -->|Pass Text| GemmaEngine
    GemmaEngine -->|Send Prompt +<br>Pydantic JSON Schema| AI
    AI -->|Return Strict JSON| GemmaEngine
    GemmaEngine -->|Save Analysis| DB
    GemmaEngine -.->|Return Payload| UI

    %% Flow 3: Drafting
    User -->|3. Click 'Draft Response'| UI
    UI -->|POST /draft| Router
    Router -->|Retrieve Text & Analysis| DB
    Router -->|Pass Data| GemmaEngine
    GemmaEngine -->|Send Prompt +<br>Pydantic JSON Schema| AI
    AI -->|Return Strict JSON Draft| GemmaEngine
    GemmaEngine -->|Save Draft| DB
    GemmaEngine -.->|Return Payload| UI

    classDef default fill:#1e1e2e,stroke:#89b4fa,stroke-width:2px,color:#cdd6f4;
    classDef storage fill:#313244,stroke:#a6e3a1,stroke-width:2px,color:#a6e3a1;
    classDef ai fill:#313244,stroke:#f38ba8,stroke-width:2px,color:#f38ba8;
    classDef user fill:#89b4fa,stroke:#b4befe,stroke-width:2px,color:#11111b;

    class DB,FS storage;
    class AI,LLM ai;
    class User user;
```

---

## Step-by-Step Functional Flow

### Phase 1: Ingestion & Privacy (The `/upload` pipeline)
1. **Upload**: The CA uploads a government notice PDF (e.g., GST DRC-01) via the React frontend.
2. **Storage**: The FastAPI backend receives the file and saves the raw PDF to the local disk (`/uploads/`).
3. **Extraction**: `PyMuPDF` reads the PDF and extracts all readable text.
4. **PII Masking**: The raw text runs through the `pii.py` engine. Regex rules identify and mask sensitive Indian identifiers (PAN, GSTIN, Aadhaar, Bank Accounts) to protect client privacy.
5. **Persistence**: The masked text is saved into the local SQLite database (`ca_assistant.db`) via SQLAlchemy. The DB assigns a unique UUID to the notice.

### Phase 2: AI Analysis (The `/analyse` pipeline)
1. **Trigger**: The CA clicks "Analyse Notice". 
2. **Context Retrieval**: The backend fetches the *masked* text from the SQLite database.
3. **LLM Query**: The `gemma.py` engine constructs a highly specific tax-law prompt. Crucially, it attaches a **Pydantic-generated JSON Schema** (`NoticeAnalysis`) to the request and sends it to the local Ollama service running `gpt-oss:120b-cloud`.
4. **Structured Output**: Ollama is forced to generate a response that perfectly matches the JSON Schema. It categorizes the notice, extracts the demand amount, deadlines, and cited statutory sections.
5. **Persistence**: The structured JSON is saved into the `notice_analyses` table in the database and returned to the frontend.

### Phase 3: Drafting & Legal Strategy (The `/draft` pipeline)
1. **Trigger**: The CA clicks "Generate Draft".
2. **Context Compilation**: The backend retrieves *both* the masked notice text AND the structured analysis from the database.
3. **LLM Query**: The engine combines the text and analysis into a new prompt, asking the AI to draft a formal response. It attaches a new JSON Schema (`DraftResponse`).
4. **Structured Output**: The AI outputs a JSON object containing the `response_text` (the letter), `points_addressed`, and `legal_references`. 
5. **Review**: The backend appends a mandatory disclaimer, saves the draft to the `draft_responses` table, and presents it to the CA for final human review.

### (Upcoming) Phase 4: Retrieval-Augmented Generation (RAG)
Currently, the LLM relies entirely on its pre-trained knowledge. In the next phase, we will inject a vector database (like `pgvector` or `ChromaDB`) between Step 2 and 3 of the Analysis and Drafting phases. This will allow the system to fetch the exact text of the CGST/IT Act sections mentioned in the notice and feed them to the LLM as ground-truth context before it writes the draft.
