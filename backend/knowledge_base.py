import hashlib
import os
import uuid

try:
    from backend.database import get_connection
    from backend.embeddings import get_documents_collection
    from backend.rag import extract_text_from_file, chunk_text, ALLOWED_EXTENSIONS
    from backend.structured_qa import inspect_structured_file, build_structured_context_and_chart, STRUCTURED_EXTENSIONS
except ImportError:
    from database import get_connection
    from embeddings import get_documents_collection
    from rag import extract_text_from_file, chunk_text, ALLOWED_EXTENSIONS
    from structured_qa import inspect_structured_file, build_structured_context_and_chart, STRUCTURED_EXTENSIONS

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_DIR = os.path.join(BASE_DIR, "documents", "knowledge_base")


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _delete_kb_chunks(collection, filename):
    try:
        collection.delete(where={"kb_source": filename})
    except Exception:
        pass


def sync_knowledge_base(kb_dir=None):
    """Scan documents/knowledge_base/ for new, modified, or deleted files and sync ChromaDB + SQLite."""
    target_dir = kb_dir or KB_DIR
    os.makedirs(target_dir, exist_ok=True)

    supported = ALLOWED_EXTENSIONS | STRUCTURED_EXTENSIONS
    disk_files = {}
    for entry in os.listdir(target_dir):
        full_path = os.path.join(target_dir, entry)
        if os.path.isfile(full_path):
            ext = os.path.splitext(entry)[1].lower()
            if ext in supported:
                disk_files[entry] = (full_path, ext)

    conn = get_connection()
    collection = get_documents_collection()
    summary = {"added": 0, "updated": 0, "deleted": 0, "unchanged": 0, "errors": 0}

    try:
        db_rows = {
            row["filename"]: dict(row)
            for row in conn.execute("SELECT * FROM knowledge_base_files").fetchall()
        }

        # 1. Handle deleted files
        for fname in list(db_rows.keys()):
            if fname not in disk_files:
                _delete_kb_chunks(collection, fname)
                conn.execute("DELETE FROM knowledge_base_files WHERE filename = ?", (fname,))
                summary["deleted"] += 1

        # 2. Handle new or modified files
        for fname, (full_path, ext) in sorted(disk_files.items()):
            fhash = _file_sha256(full_path)
            existing = db_rows.get(fname)
            if existing and existing["file_hash"] == fhash and existing["status"] == "indexed":
                summary["unchanged"] += 1
                continue

            is_update = existing is not None
            if is_update:
                _delete_kb_chunks(collection, fname)

            file_type = "structured" if ext in STRUCTURED_EXTENSIONS else "unstructured"
            try:
                if file_type == "unstructured":
                    pages = extract_text_from_file(full_path)
                    ids, docs, metas = [], [], []
                    prefix = str(uuid.uuid4())[:8]
                    c_idx = 0
                    for page_num, page_text in pages:
                        for chunk in chunk_text(page_text):
                            ids.append(f"kb_{prefix}_p{page_num}_c{c_idx}")
                            docs.append(chunk)
                            metas.append({
                                "source": fname,
                                "page": page_num,
                                "chunk_index": c_idx,
                                "user_id": "global",
                                "kb_source": fname,
                            })
                            c_idx += 1
                    if docs:
                        collection.add(ids=ids, documents=docs, metadatas=metas)
                    count_val = len(docs)
                else:
                    info = inspect_structured_file(full_path)
                    count_val = info["row_count"]

                conn.execute(
                    """
                    INSERT INTO knowledge_base_files (filename, file_hash, file_type, status, chunk_count, error_message, updated_at)
                    VALUES (?, ?, ?, 'indexed', ?, NULL, CURRENT_TIMESTAMP)
                    ON CONFLICT(filename) DO UPDATE SET
                        file_hash = excluded.file_hash,
                        file_type = excluded.file_type,
                        status = 'indexed',
                        chunk_count = excluded.chunk_count,
                        error_message = NULL,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (fname, fhash, file_type, count_val),
                )
                summary["updated" if is_update else "added"] += 1
            except Exception as exc:
                conn.execute(
                    """
                    INSERT INTO knowledge_base_files (filename, file_hash, file_type, status, chunk_count, error_message, updated_at)
                    VALUES (?, ?, ?, 'error', 0, ?, CURRENT_TIMESTAMP)
                    ON CONFLICT(filename) DO UPDATE SET
                        file_hash = excluded.file_hash,
                        status = 'error',
                        error_message = excluded.error_message,
                        updated_at = CURRENT_TIMESTAMP
                    """,
                    (fname, fhash, file_type, str(exc)),
                )
                summary["errors"] += 1

        conn.commit()
    finally:
        conn.close()

    return summary


def list_knowledge_base_files():
    """Return all tracked knowledge base files."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM knowledge_base_files ORDER BY updated_at DESC, filename ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def query_knowledge_base_structured(question, fallback_query=None, kb_dir=None):
    """Check structured KB files for relevant context and chart data."""
    target_dir = kb_dir or KB_DIR
    files = [
        f for f in list_knowledge_base_files()
        if f["file_type"] == "structured" and f["status"] == "indexed"
    ]
    for f in files:
        fpath = os.path.join(target_dir, f["filename"])
        if os.path.exists(fpath):
            try:
                ctx, chart = build_structured_context_and_chart(
                    fpath, f["filename"], question, fallback_query=fallback_query
                )
                return ctx, chart, f["filename"]
            except Exception:
                continue
    return None, None, None
