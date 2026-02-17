#!/usr/bin/env bash
# run full crawl with playwright
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
playwright install

python src/crawler_playwright.py --urls urls.txt --out data/raw_pages --snap data/snapshots
python src/site_replicator.py --in data/raw_pages --out data/replica
echo "Replica created at data/replica. Open any .html file to view."
