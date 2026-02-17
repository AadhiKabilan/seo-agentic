# src/degrade.py
import os, json
from bs4 import BeautifulSoup
from utils import ensure_dir

RAW_DIR = "data/raw_pages"
DEGRADED_DIR = "data/degraded_pages"

ensure_dir(DEGRADED_DIR)

def degrade_html(html):
    soup = BeautifulSoup(html, "lxml")

    # Remove <title>
    if soup.title:
        soup.title.decompose()

    # Remove meta description
    meta = soup.find("meta", attrs={"name":"description"})
    if meta:
        meta.decompose()

    # Corrupt H1s
    for h in soup.find_all("h1"):
        h.string = "Welcome"

    # Remove image alt attributes
    for img in soup.find_all("img"):
        if img.has_attr("alt"):
            del img["alt"]

    return str(soup)

def main():
    for fname in os.listdir(RAW_DIR):
        if not fname.endswith(".html"):
            continue
        raw_path = os.path.join(RAW_DIR, fname)
        with open(raw_path, "r", encoding="utf-8") as f:
            html = f.read()

        bad_html = degrade_html(html)

        out_name = fname.replace(".html", ".degraded.html")
        out_path = os.path.join(DEGRADED_DIR, out_name)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(bad_html)

        print("Degraded:", out_path)

if __name__ == "__main__":
    main()
