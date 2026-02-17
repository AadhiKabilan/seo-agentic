# src/site_replicator.py
import os, requests, shutil
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from utils import ensure_dir, load_json, save_json, url_to_filename

DATA_DIR = "data/raw_pages"
ASSET_ROOT = "data/assets"

def download_file(url, dest_path):
    try:
        r = requests.get(url, stream=True, timeout=15, headers={"User-Agent":"Mozilla/5.0"})
        if r.status_code == 200:
            ensure_dir(os.path.dirname(dest_path))
            with open(dest_path, "wb") as f:
                shutil.copyfileobj(r.raw, f)
            return True
    except Exception as e:
        # print("Asset download error", url, e)
        return False
    return False

def localize_html(html_path, base_url, out_html_path, asset_root=ASSET_ROOT):
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()
    soup = BeautifulSoup(html, "lxml")
    # map url -> local path
    def process_tag(tag, attr, subfolder):
        for t in soup.find_all(tag):
            if t.has_attr(attr):
                src = t[attr]
                if src.startswith("data:"):
                    continue
                full = urljoin(base_url, src)
                parsed = urlparse(full)
                # create local filename: domain/path
                safe_dir = os.path.join(asset_root, parsed.netloc)
                ensure_dir(safe_dir)
                fname = parsed.path.strip("/").replace("/", "_")
                if not fname:
                    fname = "root"
                # preserve extension
                ext = os.path.splitext(parsed.path)[1]
                if not ext:
                    ext = ".bin"
                local_name = fname + ext
                local_path = os.path.join(safe_dir, local_name)
                rel_path = os.path.relpath(local_path, os.path.dirname(out_html_path))
                if not os.path.exists(local_path):
                    ok = download_file(full, local_path)
                # rewrite tag attr to relative path
                t[attr] = rel_path.replace("\\","/")
    # images
    process_tag("img", "src", "images")
    process_tag("script", "src", "scripts")
    # css
    for l in soup.find_all("link", rel="stylesheet"):
        href = l.get("href")
        if not href:
            continue
        full = urljoin(base_url, href)
        parsed = urlparse(full)
        safe_dir = os.path.join(asset_root, parsed.netloc)
        ensure_dir(safe_dir)
        fname = parsed.path.strip("/").replace("/", "_")
        ext = os.path.splitext(parsed.path)[1] or ".css"
        local_name = fname + ext
        local_path = os.path.join(safe_dir, local_name)
        rel_path = os.path.relpath(local_path, os.path.dirname(out_html_path))
        if not os.path.exists(local_path):
            download_file(full, local_path)
        l["href"] = rel_path.replace("\\","/")
    # write out
    ensure_dir(os.path.dirname(out_html_path))
    with open(out_html_path, "w", encoding="utf-8") as f:
        f.write(str(soup))
    return out_html_path

def replicate_all(input_dir=DATA_DIR, output_dir="data/replica", asset_root=ASSET_ROOT):
    ensure_dir(output_dir)
    for fname in os.listdir(input_dir):
        if not fname.endswith(".html") and not fname.endswith(".htm"):
            continue
        html_path = os.path.join(input_dir, fname)
        json_meta = os.path.join(input_dir, fname + ".json")
        base_url = None
        if os.path.exists(json_meta):
            meta = load_json(json_meta)
            base_url = meta.get("url")
        out_html = os.path.join(output_dir, fname)
        print("Localizing:", html_path, "->", out_html)
        try:
            localize_html(html_path, base_url or "", out_html, asset_root=asset_root)
        except Exception as e:
            print("Failed localize", html_path, e)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/raw_pages")
    parser.add_argument("--out", default="data/replica")
    args = parser.parse_args()
    replicate_all(input_dir=args.input, output_dir=args.out)

