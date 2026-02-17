# src/detect.py
import os, json
from bs4 import BeautifulSoup
from utils import ensure_dir
from sentence_transformers import SentenceTransformer, util

DEGRADED_DIR = "data/degraded_pages"
OUT_PATH = "data/detections.jsonl"

MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def detect_issues(html_path):
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    soup = BeautifulSoup(html, "lxml")

    issues = []

    # title
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    if not title or len(title) < 10:
        issues.append({"type": "missing_title", "severity": "high"})


    # meta description
    meta = soup.find("meta", attrs={"name":"description"})
    meta_content = meta.get("content","").strip() if meta else ""
    if not meta_content or len(meta_content) < 30:
        issues.append({"type": "missing_meta", "severity": "high"})


    # h1 quality
    h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
    if not h1s or all(h.lower() in ["welcome","home"] for h in h1s):
        issues.append({"type": "weak_h1", "severity": "medium"})

    # image alt
    imgs = soup.find_all("img")
    missing_alt = sum(1 for img in imgs if not img.get("alt"))
    if imgs and missing_alt / max(1, len(imgs)) > 0.5:
        issues.append({"type": "missing_alt_text", "severity": "low"})

    # semantic mismatch (optional)
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
    main_text = "\n\n".join(paragraphs)
    if title and main_text:
        t_emb = MODEL.encode(title, convert_to_tensor=True)
        c_emb = MODEL.encode(main_text[:1000], convert_to_tensor=True)
        sim = util.pytorch_cos_sim(t_emb, c_emb).item()
        if sim < 0.35:
            issues.append({"type": "semantic_mismatch", "severity": "medium", "score": sim})

    return issues

def main():
    ensure_dir("data")
    with open(OUT_PATH, "w", encoding="utf-8") as out:
        for fname in os.listdir(DEGRADED_DIR):
            if not fname.endswith(".html"):
                continue
            path = os.path.join(DEGRADED_DIR, fname)
            issues = detect_issues(path)
            rec = {"page": fname, "path": path, "issues": issues}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print("Detected:", fname, "->", [i["type"] for i in issues])

    print("Saved detections to", OUT_PATH)

if __name__ == "__main__":
    main()
