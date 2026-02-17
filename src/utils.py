# src/utils.py
import os, json, re
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def url_to_filename(url):
    from urllib.parse import urlparse
    import os, re
    parsed = urlparse(url)
    safe = parsed.netloc + parsed.path
    safe = safe.strip("/").replace("/", "_")
    if not safe:
        safe = parsed.netloc
    # Always ensure .html extension
    if not safe.endswith(".html"):
        safe = safe + ".html"
    return re.sub(r'[^A-Za-z0-9_\-\.]', '_', safe)


def extract_basic_fields(html, base_url=None):
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.string.strip() if soup.title and soup.title.string else ""
    md = soup.find("meta", attrs={"name":"description"})
    meta_desc = md.get("content").strip() if md and md.get("content") else ""
    h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
    imgs = [img.get("alt","") for img in soup.find_all("img")]
    # links: normalized absolute only for href/src assets
    def abs_url(src):
        if not src:
            return None
        if base_url:
            return urljoin(base_url, src)
        return src
    assets = {
        "images": [abs_url(img.get("src")) for img in soup.find_all("img") if img.get("src")],
        "scripts": [abs_url(s.get("src")) for s in soup.find_all("script") if s.get("src")],
        "styles": [abs_url(l.get("href")) for l in soup.find_all("link", rel="stylesheet") if l.get("href")],
    }
    # main text: join paragraphs
    paragraphs = [p.get_text(separator=" ", strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
    main_text = "\n\n".join(paragraphs)[:20000]
    return {
        "title": title,
        "meta_description": meta_desc,
        "h1s": h1s,
        "img_alts": imgs,
        "assets": assets,
        "main_text": main_text
    }

def save_json(obj, path):
    ensure_dir(os.path.dirname(path) or ".")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

