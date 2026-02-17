# src/crawler_requests.py
import argparse
from utils import ensure_dir, url_to_filename, extract_basic_fields, save_json
from utils import url_to_filename
import requests, time, os

OUT_DIR = "data/raw_pages"
SNAP_DIR = "data/snapshots"

def crawl_requests(urls_file, out_dir=OUT_DIR, snap_dir=SNAP_DIR):
    ensure_dir(out_dir); ensure_dir(snap_dir)
    with open(urls_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]
    for url in urls:
        try:
            print("Fetching:", url)
            r = requests.get(url, headers={"User-Agent":"Mozilla/5.0"}, timeout=15)
            if r.status_code != 200:
                print("Status !=200", r.status_code)
            html = r.text
            fname = url_to_filename(url)
            html_path = os.path.join(out_dir, fname)
            with open(html_path, "w", encoding="utf-8") as fh:
                fh.write(html)
            fields = extract_basic_fields(html, base_url=url)
            fields.update({"url": url, "html_path": html_path})
            json_path = os.path.join(out_dir, fname + ".json")
            save_json(fields, json_path)
            print("Saved:", html_path)
        except Exception as e:
            print("Error fetching", url, e)
        time.sleep(1)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls", default="urls.txt")
    args = parser.parse_args()
    crawl_requests(args.urls)
