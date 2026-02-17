# src/compute_metrics.py
import json
from collections import defaultdict

DETECTIONS = "data/detections.jsonl"
GROUND = "data/ground_truth.jsonl"

# Load ground truth
gt = {}
with open(GROUND, "r", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        gt[r["page"]] = set(r["issues_introduced"])

# Load detections
det = {}
with open(DETECTIONS, "r", encoding="utf-8") as f:
    for line in f:
        r = json.loads(line)
        p = r["page"]
        issues = {i["type"] for i in r.get("issues", [])}
        det[p] = issues

# Compute per-issue TP/FP/FN
all_issue_types = set()
for s in gt.values():
    all_issue_types |= s

metrics = {}
for issue in sorted(all_issue_types):
    tp = fp = fn = 0
    for page, true_set in gt.items():
        predicted = det.get(page, set())
        if issue in predicted and issue in true_set:
            tp += 1
        if issue in predicted and issue not in true_set:
            fp += 1
        if issue not in predicted and issue in true_set:
            fn += 1
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * precision * recall) / (precision + recall) if precision and recall else None
    metrics[issue] = {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}

print(json.dumps(metrics, indent=2))
