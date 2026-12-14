import hashlib
import os
import re
import chromadb
from chromadb.api.types import EmbeddingFunction

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VECTOR_STORE_DIR = os.path.join(BASE_DIR, "vector_store")

_client = None


class LocalHashEmbeddingFunction(EmbeddingFunction):
    """Offline deterministic 128-dim bag-of-words hash embedding for ChromaDB."""

    def __init__(self, dim=128):
        self.dim = dim

    @staticmethod
    def name():
        return "local_hash_128"

    def __call__(self, input):
        embeddings = []
        for text in input:
            vec = [0.0] * self.dim
            tokens = re.findall(r"\w+", (text or "").lower())
            for tok in tokens:
                idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % self.dim
                vec[idx] += 1.0
            norm = sum(v * v for v in vec) ** 0.5
            if norm > 0:
                vec = [v / norm for v in vec]
            embeddings.append(vec)
        return embeddings


def get_chroma_client():
    """Return a persistent ChromaDB client."""
    global _client
    if _client is None:
        os.makedirs(VECTOR_STORE_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=VECTOR_STORE_DIR)
    return _client


def get_documents_collection(name="academic_docs_local"):
    """Return or create the ChromaDB collection for academic documents."""
    client = get_chroma_client()
    return client.get_or_create_collection(
        name=name,
        embedding_function=LocalHashEmbeddingFunction(),
        metadata={"hnsw:space": "cosine"},
    )
