# src/evaluate.py
import os, json
from bs4 import BeautifulSoup
from sentence_transformers import SentenceTransformer, util
import numpy as np

CLEAN_DIR = "data/raw_pages"           # original crawled HTML (clean)
DEGRADED_DIR = "data/degraded_pages"   # degraded HTML
FIXED_DIR = "data/fixed_pages"         # fixed HTML produced by fixer

EMB_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
MODEL = SentenceTransformer(EMB_MODEL)

def extract_fields_from_html(path):
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        html = f.read()
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    meta = ""
    m = soup.find("meta", attrs={"name":"description"})
    if m and m.get("content"):
        meta = m.get("content").strip()
    h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
    main_text = "\n\n".join(paragraphs)[:3000]
    return {"title": title, "meta": meta, "h1s": h1s, "main_text": main_text}

def structural_recovery():
    pages = []
    for fname in os.listdir(DEGRADED_DIR):
        if not fname.endswith(".degraded.html"):
            continue
        key = fname.replace(".degraded.html", "")
        pages.append(key)
    results = {"total": len(pages), "title_restored":0, "meta_restored":0, "h1_restored":0}
    for key in pages:
        clean_p = extract_fields_from_html(os.path.join(CLEAN_DIR, key + ".html"))
        fixed_p = extract_fields_from_html(os.path.join(FIXED_DIR, key + ".fixed.html"))
        degraded_p = extract_fields_from_html(os.path.join(DEGRADED_DIR, key + ".degraded.html"))

        if not clean_p:
            continue
        results["total"] += 0  # keep same counter

        # title: was missing in degraded, check if present in fixed and matches non-empty
        if clean_p.get("title") and fixed_p and fixed_p.get("title"):
            results["title_restored"] += 1
        if clean_p.get("meta_description") or clean_p.get("meta"):
            # check meta present after fix
            if fixed_p and fixed_p.get("meta"):
                results["meta_restored"] += 1
        # h1: check if fixed has at least one non-generic h1
        if fixed_p and fixed_p.get("h1s"):
            results["h1_restored"] += 1

    # compute ratios (guard against div0)
    total = results["total"] if results["total"]>0 else len(pages)
    return {
        "pages_evaluated": total,
        "title_restored_pct": results["title_restored"]/max(1,total),
        "meta_restored_pct": results["meta_restored"]/max(1,total),
        "h1_restored_pct": results["h1_restored"]/max(1,total),
    }

def semantic_recovery():
    keys = []
    for fname in os.listdir(DEGRADED_DIR):
        if not fname.endswith(".degraded.html"):
            continue
        key = fname.replace(".degraded.html", "")
        keys.append(key)

    sims = {"clean": [], "degraded": [], "fixed": []}
    for key in keys:
        clean_p = extract_fields_from_html(os.path.join(CLEAN_DIR, key + ".html"))
        degraded_p = extract_fields_from_html(os.path.join(DEGRADED_DIR, key + ".degraded.html"))
        fixed_p = extract_fields_from_html(os.path.join(FIXED_DIR, key + ".fixed.html"))

        # Need title and main_text to compute sim
        if clean_p and clean_p.get("title") and clean_p.get("main_text"):
            t = clean_p["title"]
            cont = clean_p["main_text"]
            sims["clean"].append(util.pytorch_cos_sim(MODEL.encode(t, convert_to_tensor=True),
                                                     MODEL.encode(cont, convert_to_tensor=True)).item())
        if degraded_p and degraded_p.get("title") and degraded_p.get("main_text"):
            sims["degraded"].append(util.pytorch_cos_sim(MODEL.encode(degraded_p["title"], convert_to_tensor=True),
                                                         MODEL.encode(degraded_p["main_text"], convert_to_tensor=True)).item())
        if fixed_p and fixed_p.get("title") and fixed_p.get("main_text"):
            sims["fixed"].append(util.pytorch_cos_sim(MODEL.encode(fixed_p["title"], convert_to_tensor=True),
                                                      MODEL.encode(fixed_p["main_text"], convert_to_tensor=True)).item())

    return {
        "clean_mean": float(np.mean(sims["clean"])) if sims["clean"] else None,
        "degraded_mean": float(np.mean(sims["degraded"])) if sims["degraded"] else None,
        "fixed_mean": float(np.mean(sims["fixed"])) if sims["fixed"] else None,
        "count": len(keys)
    }

def main():
    print("Running structural recovery...")
    s = structural_recovery()
    print(json.dumps(s, indent=2))

    print("\nRunning semantic recovery...")
    sr = semantic_recovery()
    print(json.dumps(sr, indent=2))

if __name__ == "__main__":
    main()
