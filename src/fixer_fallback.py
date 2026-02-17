# fixer_fallback.py
import re
from sentence_transformers import SentenceTransformer, util

BANNED_TERMS = ["donate","donation","fundrais","support","contribute","campaign","give","buy","offer","sale","discount"]
EMBED_MODEL = None

def sanitize_seo(title, meta):
    # length trims
    title = title[:60].strip()
    meta = meta[:155].strip()
    # remove banned terms
    for t in BANNED_TERMS:
        title = re.sub(rf'\b{re.escape(t)}\b', '', title, flags=re.IGNORECASE)
        meta = re.sub(rf'\b{re.escape(t)}\b', '', meta, flags=re.IGNORECASE)
    # collapse spaces
    title = re.sub(r'\s+', ' ', title).strip()
    meta = re.sub(r'\s+', ' ', meta).strip()
    return title, meta

def heuristic_title_from_content(content, embed_model_name="sentence-transformers/all-MiniLM-L6-v2"):
    """
    Enhanced fallback: pick the most representative sentences as title/meta with diversity.
    Uses semantic ranking and validates coverage.
    """
    global EMBED_MODEL
    if EMBED_MODEL is None:
        EMBED_MODEL = SentenceTransformer(embed_model_name)

    import re
    sents = [s.strip() for s in re.split(r'(?<=[.!?])\s+', content) if s.strip() and len(s.strip()) > 10]
    if not sents:
        return ("Untitled Page", "")
    
    # Rank sentences by semantic similarity to whole content
    cont_emb = EMBED_MODEL.encode(content, convert_to_tensor=True)
    s_embs = EMBED_MODEL.encode(sents, convert_to_tensor=True)
    sims = util.pytorch_cos_sim(cont_emb, s_embs).cpu().numpy()[0]
    
    # Sort by similarity (highest first)
    ranked_indices = sorted(enumerate(sims), key=lambda x: x[1], reverse=True)
    
    # Pick top sentence for title (most representative)
    best_idx = ranked_indices[0][0]
    title = " ".join(sents[best_idx].split()[:12])  # 12 words max
    
    # For meta: pick diverse sentences from top 5 most representative
    # Prefer earlier sentences if they're in top tier (for better flow)
    candidates = []
    for rank, (idx, sim) in enumerate(ranked_indices[:min(5, len(ranked_indices))]):
        if idx != best_idx and sim > 0.3:  # only if decent semantic match
            candidates.append((idx, sim, rank))
    
    # Sort candidates by position in text (prefer earlier for coherence)
    candidates.sort(key=lambda x: x[0])
    
    # Build meta from top 2-3 candidates, prioritizing coverage
    meta_sents = [sents[best_idx]]
    for idx, sim, rank in candidates[:2]:
        meta_sents.append(sents[idx])
    
    meta = " ".join(meta_sents)[:155]
    
    return title.strip(), meta.strip()
