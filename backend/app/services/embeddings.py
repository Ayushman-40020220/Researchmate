"""Optional local semantic vectors. The core app works without model downloads."""

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_model = None


def encode_texts(texts: list[str]) -> list[list[float]]:
    global _model
    from sentence_transformers import SentenceTransformer

    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    vectors = _model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return vectors.tolist()


def faiss_rank(query_vector: list[float], vectors: list[list[float]], limit: int) -> list[tuple[int, float]]:
    """Return cosine scores using FAISS inner product on normalized vectors."""
    import faiss
    import numpy as np

    matrix = np.asarray(vectors, dtype="float32")
    query = np.asarray([query_vector], dtype="float32")
    index = faiss.IndexFlatIP(matrix.shape[1])
    index.add(matrix)
    scores, ids = index.search(query, min(limit, len(vectors)))
    return [(int(idx), float(score)) for idx, score in zip(ids[0], scores[0]) if idx >= 0]
