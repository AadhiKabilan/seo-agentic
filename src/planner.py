# src/planner.py
import json

IN_PATH = "data/detections.jsonl"
OUT_PATH = "data/plans.jsonl"

SEVERITY_SCORE = {"high": 3, "medium": 2, "low": 1}

def score_issue(issue):
    return SEVERITY_SCORE.get(issue.get("severity","low"), 1)

def main():
    with open(IN_PATH, "r", encoding="utf-8") as f, open(OUT_PATH, "w", encoding="utf-8") as out:
        for line in f:
            rec = json.loads(line)
            issues = rec["issues"]
            scored = sorted(
                [{"type": i["type"], "severity": i.get("severity","low"), "score": score_issue(i)} for i in issues],
                key=lambda x: x["score"], reverse=True
            )
            plan = {
                "page": rec["page"],
                "path": rec["path"],
                "plan": scored
            }
            out.write(json.dumps(plan, ensure_ascii=False) + "\n")
            print("Plan:", rec["page"], "->", [p["type"] for p in scored])

    print("Saved plans to", OUT_PATH)

if __name__ == "__main__":
    main()
