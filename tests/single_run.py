# tests/single_run.py
import json, os
from bs4 import BeautifulSoup
from sentence_transformers import SentenceTransformer, util
from ollama import chat   # you already have ollama python client

MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

# --- helpers (small)
def load_page_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def degrade_html_str(html):
    soup = BeautifulSoup(html, "lxml")
    if soup.title:
        soup.title.decompose()
    meta = soup.find("meta", attrs={"name":"description"})
    if meta:
        meta.decompose()
    for h in soup.find_all("h1"):
        h.string = "Welcome"
    for img in soup.find_all("img"):
        if img.has_attr("alt"):
            del img["alt"]
    return str(soup)

def detect_simple(fields):
    issues = []
    if not fields.get("title"):
        issues.append("missing_title")
    if not fields.get("meta_description"):
        issues.append("missing_meta")
    if not fields.get("h1s"):
        issues.append("missing_h1")
    # semantic
    title = fields.get("title","")
    content = fields.get("main_text","")
    sim = 0.0
    if title and content:
        s1 = MODEL.encode(title, convert_to_tensor=True)
        s2 = MODEL.encode(content, convert_to_tensor=True)
        sim = util.pytorch_cos_sim(s1, s2).item()
        if sim < 0.38:
            issues.append("semantic_mismatch")
    return issues, sim

# --- Run single page test
raw_json = "data/raw_pages/www.wikipedia.org.html.json"   # change to whichever exists
page = load_page_json(raw_json)
html_path = page["html_path"]
with open(html_path, "r", encoding="utf-8") as f:
    html = f.read()

# Degrade
bad_html = degrade_html_str(html)
bad_fields = load_page_json(raw_json).copy()
# re-extract basic fields quickly:
from bs4 import BeautifulSoup
bad_soup = BeautifulSoup(bad_html,"lxml")
bad_fields["title"] = bad_soup.title.string.strip() if bad_soup.title and bad_soup.title.string else ""
bad_fields["meta_description"] = ""
bad_fields["h1s"] = [h.get_text(strip=True) for h in bad_soup.find_all("h1")]
bad_fields["main_text"] = "\n\n".join([p.get_text(strip=True) for p in bad_soup.find_all("p")])

issues, sim = detect_simple(bad_fields)
print("Detected issues:", issues, "sim:", sim)

# Ask LLM for fixes (use concise prompts)
prompt = f"""
You are an SEO assistant.

Task:
Generate SEO-optimized metadata for a webpage.

Rules:
- Title: max 60 characters, 6–10 words
- Meta description: max 155 characters, 1–2 sentences
- Do NOT include donation, fundraising, marketing, pricing, or call-to-action language.
- Do NOT mention updates, appeals, or campaigns.
- Reflect the main topic of the page content.
- Output JSON only with keys: title, meta
- No emojis, no markdown, no extra text.

Page content:
{bad_fields['main_text'][:1200]}

Return ONLY valid JSON.
"""


response = chat(model="llama2:7b", messages=[{"role":"user","content":prompt}])
reply = response.message.content.strip()
print("LLM reply:\n", reply)
