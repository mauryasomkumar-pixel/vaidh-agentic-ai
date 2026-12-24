import json
from typing import Any
import numpy as np
from config import DATA_DIR


def load_rag_profile(profile: str = "metadata") -> tuple[list[dict], np.ndarray]:
    """
    Load chunks and precomputed embeddings for a supplied RAG profile.
    profile: 'plain' | 'metadata'
    """
    rag_dir = DATA_DIR / "rag" / profile
    chunks_path = rag_dir / "chunks.jsonl"
    emb_path = rag_dir / "embeddings.npy"

    chunks: list[dict[str, Any]] = []
    with open(chunks_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                chunks.append(json.loads(line))

    embeddings = np.load(emb_path)
    return chunks, embeddings


def _lexical_score(chunk: dict[str, Any], q_terms: list[str]) -> int:
    text = json.dumps(chunk).lower()
    return sum(text.count(t) for t in q_terms)


def _apply_diversity_cap(
    scored_items: list[tuple[float, dict[str, Any]]],
    top_k: int,
    max_per_doc: int,
) -> list[dict[str, Any]]:
    """Select top_k items while capping chunks per document_id."""
    selected: list[dict[str, Any]] = []
    doc_counts: dict[str, int] = {}
    for score, chunk in scored_items:
        doc_id = chunk.get("document_id", "unknown")
        if max_per_doc > 0 and doc_counts.get(doc_id, 0) >= max_per_doc:
            continue
        selected.append({"score": round(float(score), 4), **chunk})
        doc_counts[doc_id] = doc_counts.get(doc_id, 0) + 1
        if len(selected) >= top_k:
            break
    return selected


def keyword_search_chunks(
    query: str,
    profile: str = "metadata",
    top_k: int = 5,
    max_per_doc: int = 1,
) -> list[dict[str, Any]]:
    """
    Stage-1 / Baseline lexical retrieval with per-document diversity cap.
    Kept compatible with ui.py and existing callers.
    """
    chunks, _ = load_rag_profile(profile)
    q_terms = [t.lower() for t in query.split() if len(t) > 2]

    scored: list[tuple[float, dict[str, Any]]] = []
    for c in chunks:
        s = _lexical_score(c, q_terms)
        if s > 0:
            scored.append((float(s), c))

    scored.sort(key=lambda x: x[0], reverse=True)
    return _apply_diversity_cap(scored, top_k=top_k, max_per_doc=max_per_doc)


def hybrid_search_chunks(
    query: str,
    profile: str = "metadata",
    top_k: int = 5,
    max_per_doc: int = 1,
    alpha: float = 0.5,
) -> list[dict[str, Any]]:
    """
    Two-stage Hybrid Retrieval (Lexical + Supplied Embeddings Cosine Similarity):
    1. Normalize lexical scores to [0, 1] and find the top-1 seed chunk.
    2. Compute cosine similarity across supplied embeddings.npy against the seed vector.
    3. Blend: final_score = alpha * norm_lexical + (1 - alpha) * cosine_sim
    4. Apply per-document diversity cap (max_per_doc).
    """
    chunks, embeddings = load_rag_profile(profile)
    if not chunks or len(embeddings) != len(chunks):
        return keyword_search_chunks(query, profile=profile, top_k=top_k, max_per_doc=max_per_doc)

    q_terms = [t.lower() for t in query.split() if len(t) > 2]
    lex_scores = np.array([_lexical_score(c, q_terms) for c in chunks], dtype=np.float32)

    max_lex = float(lex_scores.max()) if lex_scores.size else 0.0
    if max_lex == 0.0:
        return []

    norm_lex = lex_scores / max_lex
    seed_idx = int(np.argmax(lex_scores))

    # L2-normalized cosine similarity against seed chunk embedding
    emb = embeddings.astype(np.float32)
    norms = np.linalg.norm(emb, axis=1, keepdims=True)
    norms[norms == 0] = 1e-12
    emb_norm = emb / norms
    cos_sim = emb_norm @ emb_norm[seed_idx]
    cos_sim = np.clip(cos_sim, 0.0, 1.0)

    blended = alpha * norm_lex + (1.0 - alpha) * cos_sim

    scored = [(float(blended[i]), chunks[i]) for i in range(len(chunks))]
    scored.sort(key=lambda x: x[0], reverse=True)
    return _apply_diversity_cap(scored, top_k=top_k, max_per_doc=max_per_doc)


def compare_retrieval_methods(query: str, top_k: int = 5) -> None:
    """Print an evaluation-safe side-by-side comparison (Lexical vs Hybrid)."""
    print(f"Query: {query}\n")
    for profile in ("plain", "metadata"):
        lex_hits = keyword_search_chunks(query, profile=profile, top_k=top_k, max_per_doc=1)
        hyb_hits = hybrid_search_chunks(query, profile=profile, top_k=top_k, max_per_doc=1, alpha=0.5)

        lex_docs = [h.get("document_id") for h in lex_hits]
        hyb_docs = [h.get("document_id") for h in hyb_hits]
        overlap = len(set(lex_docs) & set(hyb_docs))

        print(f"=== Profile: {profile} ===")
        print(f"  Lexical unique docs ({len(set(lex_docs))}): {lex_docs}")
        print(f"  Hybrid  unique docs ({len(set(hyb_docs))}): {hyb_docs}")
        print(f"  Overlap between Lexical & Hybrid: {overlap}/{top_k}")
        print(f"  Top Hybrid Scores: {[h['score'] for h in hyb_hits]}\n")


if __name__ == "__main__":
    q = "no dues certificate coercion full and final settlement"
    compare_retrieval_methods(q, top_k=5)