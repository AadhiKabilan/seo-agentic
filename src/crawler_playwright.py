# src/crawler_playwright.py
import argparse, os, time
from playwright.sync_api import sync_playwright
from utils import ensure_dir, url_to_filename, extract_basic_fields, save_json

OUT_DIR = "data/raw_pages"
SNAP_DIR = "data/snapshots"

def crawl_and_save(urls_file, out_dir=OUT_DIR, snap_dir=SNAP_DIR, wait_for=1500):
    ensure_dir(out_dir); ensure_dir(snap_dir)
    with open(urls_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip()]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for url in urls:
            print("Crawling:", url)
            page = browser.new_page()
            try:
                page.set_default_navigation_timeout(60000)
                page.goto(url, wait_until="networkidle", timeout=60000)
                time.sleep(wait_for/1000.0)
                content = page.content()

                fname = url_to_filename(url)
                html_path = os.path.join(out_dir, fname)

                with open(html_path, "w", encoding="utf-8") as fh:
                    fh.write(content)

                print("HTML saved:", html_path)

                snap_path = os.path.join(snap_dir, fname + ".png")
                page.screenshot(path=snap_path, full_page=True)

                fields = extract_basic_fields(content, base_url=url)
                fields.update({"url": url, "html_path": html_path, "screenshot": snap_path})
                json_path = os.path.join(out_dir, fname + ".json")
                save_json(fields, json_path)

                print("JSON saved:", json_path)
            except Exception as e:
                print("Error crawling", url, "->", e)
            finally:
                page.close()
        browser.close()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--urls", default="urls.txt")
    parser.add_argument("--out", default=OUT_DIR)
    parser.add_argument("--snap", default=SNAP_DIR)
    parser.add_argument("--wait", type=int, default=1500)
    args = parser.parse_args()
    crawl_and_save(args.urls, args.out, args.snap, args.wait)
