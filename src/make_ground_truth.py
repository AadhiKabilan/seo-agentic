# src/make_ground_truth.py
import os, json

DEGRADED_DIR = "data/degraded_pages"
OUT = "data/ground_truth.jsonl"

# This matches the actions in src/degrade.py
# We assume degrade removed title, meta, set h1 -> "Welcome", removed many alt attrs.
with open(OUT, "w", encoding="utf-8") as out:
    for fname in os.listdir(DEGRADED_DIR):
        if not fname.endswith(".degraded.html"):
            continue
        rec = {"page": fname, "issues_introduced": ["missing_title","missing_meta","weak_h1","missing_alt_text"]}
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
print("Wrote ground truth to", OUT)
