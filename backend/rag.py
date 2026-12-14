import os
import re
import uuid
from pypdf import PdfReader
import docx

try:
    from backend.database import get_connection
    from backend.embeddings import get_documents_collection
except ImportError:
    from database import get_connection
    from embeddings import get_documents_collection

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def clean_text(text):
    """Normalize whitespace and strip control characters."""
    text = re.sub(r"\s+", " ", text or "").strip()
    return text


def chunk_text(text, chunk_size=600, overlap=100):
    """Split text into overlapping character chunks."""
    if not text:
        return []
    chunks = []
    start = 0
    length = len(text)
    while start < length:
        end = min(start + chunk_size, length)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == length:
            break
        start = max(0, end - overlap)
    return chunks


def extract_text_from_file(file_path):
    """Extract (page_number, text) tuples from PDF or TXT files."""
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}'. Allowed: .pdf, .txt")

    pages = []
    if ext == ".pdf":
        reader = PdfReader(file_path)
        for idx, page in enumerate(reader.pages, start=1):
            raw = page.extract_text() or ""
            cleaned = clean_text(raw)
            if cleaned:
                pages.append((idx, cleaned))
    elif ext == ".txt":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            cleaned = clean_text(f.read())
            if cleaned:
                pages.append((1, cleaned))
    elif ext == ".docx":
        doc = docx.Document(file_path)
        full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        cleaned = clean_text(full_text)
        if cleaned:
            pages.append((1, cleaned))
    return pages


def ingest_document(file_path, original_name, uploaded_by=None, user_id=None):
    """Extract, chunk, embed, and store an academic document in ChromaDB and SQLite."""
    pages = extract_text_from_file(file_path)
    if not pages:
        return {"success": False, "error": "No readable text found in the document."}

    collection = get_documents_collection()
    doc_id_prefix = str(uuid.uuid4())[:8]

    ids = []
    documents = []
    metadatas = []

    chunk_counter = 0
    for page_num, page_text in pages:
        for chunk in chunk_text(page_text):
            ids.append(f"{doc_id_prefix}_p{page_num}_c{chunk_counter}")
            documents.append(chunk)
            meta = {
                "source": original_name,
                "page": page_num,
                "chunk_index": chunk_counter,
            }
            if user_id is not None:
                meta["user_id"] = str(user_id)
            else:
                meta["user_id"] = "global"
            metadatas.append(meta)
            chunk_counter += 1

    if not documents:
        return {"success": False, "error": "Document produced zero text chunks."}

    collection.add(ids=ids, documents=documents, metadatas=metadatas)

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO documents (filename, original_name, uploaded_by, chunk_count)
            VALUES (?, ?, ?, ?)
            """,
            (os.path.basename(file_path), original_name, uploaded_by, len(documents)),
        )
        conn.commit()
    finally:
        conn.close()

    return {
        "success": True,
        "message": f"Ingested '{original_name}' ({len(documents)} chunks across {len(pages)} page(s)).",
        "chunk_count": len(documents),
    }


def retrieve_relevant_chunks(query, top_k=4, user_id=None):
    """Retrieve top_k relevant document chunks from ChromaDB, isolated by user_id + global."""
    collection = get_documents_collection()
    if collection.count() == 0:
        return []

    where_filter = None
    if user_id is not None:
        where_filter = {"user_id": {"$in": [str(user_id), "global"]}}

    try:
        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, collection.count()),
            where=where_filter,
        )
    except Exception:
        results = collection.query(
            query_texts=[query],
            n_results=min(top_k, collection.count()),
        )

    chunks = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    dists = results.get("distances", [[]])[0]

    for doc, meta, dist in zip(docs, metas, dists):
        chunks.append({
            "text": doc,
            "source": meta.get("source", "Unknown"),
            "page": meta.get("page", 1),
            "distance": round(float(dist), 4),
        })
    return chunks


def list_documents():
    """Return list of uploaded academic documents from SQLite."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM documents ORDER BY uploaded_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
