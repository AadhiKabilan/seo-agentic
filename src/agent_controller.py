# src/agent_controller.py
import os, json
from utils import ensure_dir, load_json, save_json

# file locations (convention)
RAW_DIR = "data/raw_pages"
DEGRADED_DIR = "data/degraded_pages"   # optional
DETECTIONS = "data/detections.jsonl"
PLANS = "data/plans.jsonl"
FIXES = "data/fixes.jsonl"

def run_crawler(urls_file):
    print("Run crawler (Playwright recommended). See crawler_playwright.py")
    os.system(f"python src/crawler_playwright.py --urls {urls_file}")

def run_detection(in_dir=RAW_DIR, out_file="data/detections.jsonl"):
    print("Run detection (rule + semantic)")
    os.system(f"python src/detect.py --in data/raw_pages --out {out_file}")

def run_planner(in_detections="data/detections.jsonl", out_plans="data/plans.jsonl"):
    print("Run planner")
    os.system(f"python src/planner.py --infile {in_detections} --out {out_plans}")

def run_fixer(in_plans="data/plans.jsonl", pages_dir="data/raw_pages", out_fixes="data/fixes.jsonl"):
    print("Run fixer (this will call an LLM or fallback heuristic)")
    os.system(f"python src/fixer.py --plans {in_plans} --pages {pages_dir} --out {out_fixes}")

def run_full(urls_file="urls.txt"):
    run_crawler(urls_file)
    run_detection()
    run_planner()
    run_fixer()
    print("Pipeline finished. Check data/ folder for outputs.")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls", default="urls.txt")
    args = parser.parse_args()
    run_full(args.urls)
