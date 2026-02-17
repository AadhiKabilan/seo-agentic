# src/fixer.py
import os, json, time
from bs4 import BeautifulSoup
from utils import ensure_dir
from utils_clean import remove_banner_nodes
from fixer_llm_helper import llm_generate_title_meta
from fixer_fallback import sanitize_seo, heuristic_title_from_content
from sentence_transformers import SentenceTransformer, util

# Minimum acceptable semantic similarity threshold
MIN_ACCEPTABLE_SIM = 0.40

# Paths
DEGRADED_DIR = "data/degraded_pages"
FIXED_DIR = "data/fixed_pages"
PLANS_FILE = "data/plans.jsonl"
OUT_FIXES = "data/fixes.jsonl"

ensure_dir(FIXED_DIR)

# Embeddings model for semantic gating
EMB_MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# Fix top N issues per page
TOP_ISSUES_TO_FIX = 2

BANNED = ["donate","donation","fundrais","support","contribute","campaign","buy","sale","discount"]

def semantic_sim(title, text):
    if not title or not text:
        return 0.0
    t_emb = EMB_MODEL.encode(title, convert_to_tensor=True)
    c_emb = EMB_MODEL.encode(text[:1200], convert_to_tensor=True)
    return util.pytorch_cos_sim(t_emb, c_emb).item()

def apply_title_meta_h1(html, title, meta):
    soup = BeautifulSoup(html, "lxml")

    # Ensure <head>
    if not soup.head:
        head = soup.new_tag("head")
        if soup.html:
            soup.html.insert(0, head)
        else:
            soup.insert(0, head)

    # Title
    if soup.title:
        soup.title.string = title
    else:
        t = soup.new_tag("title")
        t.string = title
        soup.head.append(t)

    # Meta description
    meta_tag = soup.find("meta", attrs={"name":"description"})
    if meta_tag:
        meta_tag["content"] = meta
    else:
        m = soup.new_tag("meta")
        m.attrs["name"] = "description"
        m.attrs["content"] = meta
        soup.head.append(m)

    # H1 fix (replace generic)
    h1s = soup.find_all("h1")
    if not h1s:
        h = soup.new_tag("h1")
        h.string = title
        if soup.body:
            soup.body.insert(0, h)
    else:
        for h in h1s:
            if h.get_text(strip=True).lower() in ["welcome", "home", ""]:
                h.string = title

    return str(soup)

def process_plan(plan_rec):
    page = plan_rec.get("page")
    path = plan_rec.get("path")
    if not path or not os.path.exists(path):
        print("Missing degraded HTML for", page)
        return None

    with open(path, "r", encoding="utf-8") as f:
        html = f.read()

    # Enhanced content extraction: gather from multiple sources
    cleaned_html = remove_banner_nodes(html)
    soup_clean = BeautifulSoup(cleaned_html, "lxml")
    
    content_parts = []
    
    # Headings (h1, h2, h3)
    for tag in soup_clean.find_all(["h1", "h2", "h3"]):
        text = tag.get_text(" ", strip=True)
        if text and len(text) > 5:
            content_parts.append(text)
    
    # Paragraphs
    for p in soup_clean.find_all("p"):
        text = p.get_text(" ", strip=True)
        if text and len(text) > 10:
            content_parts.append(text)
    
    # Article and main content divs
    for div in soup_clean.find_all("div", class_=None):
        # Only if it has minimal nesting (avoid nested divs)
        if len(div.find_all("div")) <= 2:
            text = div.get_text(" ", strip=True)
            if text and len(text) > 20 and len(text) < 500:
                content_parts.append(text)
    
    main_text = "\n\n".join(content_parts)
    
    # If still too short, add any remaining text content
    if len(main_text) < 200:
        remaining = soup_clean.get_text(" ", strip=True)
        if len(remaining) > len(main_text):
            main_text = remaining

    snippet = main_text[:800]  # keep LLM fast

    top_issues = [p["type"] for p in plan_rec.get("plan", [])][:TOP_ISSUES_TO_FIX]
    need_llm = any(t in top_issues for t in ["missing_title","missing_meta","semantic_mismatch"])

    # Baseline similarity: compare degraded title (often missing/weak)
    soup_deg = BeautifulSoup(html, "lxml")
    deg_title = soup_deg.title.string.strip() if soup_deg.title and soup_deg.title.string else ""
    before_sim = semantic_sim(deg_title, main_text)
    
    # For degraded pages with empty/weak titles, use minimum acceptable threshold
    # instead of 0.0, to avoid spurious "improvements"
    if before_sim < 0.15:  # degraded had essentially no semantic alignment
        baseline_for_gate = MIN_ACCEPTABLE_SIM
    else:
        baseline_for_gate = before_sim


    # Try LLM
    title, meta = None, None
    used_llm = False
    if need_llm:
        llm_res = llm_generate_title_meta(snippet)
        if llm_res and isinstance(llm_res, dict):
            title_raw = llm_res.get("title","")
            meta_raw = llm_res.get("meta","")
            # Coerce to strings
            title_raw = title_raw if isinstance(title_raw, str) else json.dumps(title_raw, ensure_ascii=False)
            meta_raw = meta_raw if isinstance(meta_raw, str) else json.dumps(meta_raw, ensure_ascii=False)
            title, meta = sanitize_seo(title_raw.strip(), meta_raw.strip())
            combined = (title + " " + meta).lower()
            if title and meta and not any(b in combined for b in BANNED):
                used_llm = True

    # Fallback heuristic if LLM invalid
    if not used_llm:
        title, meta = heuristic_title_from_content(main_text)

    # Semantic gate: accept only if meets minimum quality AND improves over baseline
    after_sim = semantic_sim(title, main_text)
    if after_sim < baseline_for_gate or after_sim < before_sim + 0.05:
        # Fallback to heuristic if quality is insufficient
        title, meta = heuristic_title_from_content(main_text)
        after_sim = semantic_sim(title, main_text)  # Re-evaluate fallback quality
        used_llm = False

    # Apply fixes
    fixed_html = apply_title_meta_h1(html, title, meta)

    fixed_name = os.path.basename(path).replace(".degraded.html", ".fixed.html")
    fixed_path = os.path.join(FIXED_DIR, fixed_name)
    with open(fixed_path, "w", encoding="utf-8") as fh:
        fh.write(fixed_html)

    return {
        "page": page,
        "original_path": path,
        "fixed_path": fixed_path,
        "title": title,
        "meta": meta,
        "used_llm": used_llm,
        "before_sim": before_sim,
        "after_sim": after_sim,
        "timestamp": int(time.time())
    }

def main():
    if not os.path.exists(PLANS_FILE):
        print("Plans file missing:", PLANS_FILE)
        return

    written = 0
    with open(OUT_FIXES, "w", encoding="utf-8") as outf:
        with open(PLANS_FILE, "r", encoding="utf-8") as fin:
            for line in fin:
                try:
                    plan_rec = json.loads(line)
                except:
                    continue
                print("Processing:", plan_rec.get("page"))
                rec = process_plan(plan_rec)
                if rec:
                    outf.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    print("✓ Fixed:", rec["page"], "| used_llm:", rec["used_llm"], "| sim:", round(rec["after_sim"], 3))
                    written += 1
                else:
                    print("✗ Skipped:", plan_rec.get("page"))
    print(f"Done. Wrote {written} records to {OUT_FIXES}. Fixed pages in {FIXED_DIR}")

if __name__ == "__main__":
    main()
