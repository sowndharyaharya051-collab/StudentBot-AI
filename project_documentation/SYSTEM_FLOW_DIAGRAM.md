# System Flow Diagrams

## 1. End-to-End Chatbot & Hybrid RAG Workflow

```mermaid
flowchart TD
    U[User in Browser] -->|POST /api/chat| API[Flask app.py]
    API -->|Session Check| AUTH[auth.py]
    AUTH -->|Authorized User| BOT[chatbot.py: generate_chat_response]
    BOT --> INTENT[classify_intents]

    INTENT -->|attendance / marks / analysis| SQL[SQLite + Pandas]
    INTENT -->|prediction| ML[prediction.py: NumpyLinearRegressor]
    INTENT -->|class_analytics - Faculty Only| CLASS[analysis.py: get_class_analytics]
    INTENT -->|Active CSV/XLSX| STRUCT[structured_qa.py: Pandas + openpyxl]
    INTENT -->|rag / strict_doc_only| RAG[rag.py + ChromaDB]
    INTENT -->|general| GEN[General Academic Mode]

    SQL --> CTX[Authorized Context Builder]
    ML --> CTX
    CLASS --> CTX
    STRUCT --> CTX
    RAG -->|cosine distance <= 0.72| CTX
    GEN --> CTX

    CTX -->|system_instruction + prompt| GEMINI[Google Gemini API: gemini-3.5-flash-lite]
    GEMINI -->|Reply + Sources + Chart Data| API
    API -->|Save to chat_messages| DB[(SQLite)]
    API -->|JSON Response| U
```

## 2. Knowledge Base Auto-Sync Flow

```mermaid
flowchart LR
    START[Server Startup / Faculty Sync] --> SCAN[Scan documents/knowledge_base/]
    SCAN --> HASH[Compute SHA-256 Hash]
    HASH -->|New or Modified| PARSE{File Type?}
    PARSE -->|PDF / DOCX / TXT| CHUNK[Extract & Chunk Text] --> CHROMA[(ChromaDB global)]
    PARSE -->|CSV / XLSX| PD[Inspect with Pandas]
    CHROMA --> DB[(knowledge_base_files)]
    PD --> DB
    HASH -->|Deleted from Disk| DEL[Delete ChromaDB Chunks & DB Row]
```
