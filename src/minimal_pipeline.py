# minimal_pipeline.py (call per page)
from utils_clean import remove_banner_nodes
from fixer_llm_helper import llm_generate_title_meta
from fixer_fallback import sanitize_seo, heuristic_title_from_content
from bs4 import BeautifulSoup
import json, os

def process_page(page_json_path, html_path, out_fixed_path=None):
    # load raw html
    with open(html_path, "r", encoding="utf-8") as f:
        html = f.read()

    # 1) remove banners
    cleaned_html = remove_banner_nodes(html)
    soup = BeautifulSoup(cleaned_html, "lxml")
    # extract cleaned main_text
    paragraphs = [p.get_text(" ", strip=True) for p in soup.find_all("p") if p.get_text(strip=True)]
    main_text = "\n\n".join(paragraphs)

    # 2) take short snippet for LLM
    snippet = main_text[:1000]

    # 3) call LLM
    result = llm_generate_title_meta(snippet)

    if result and isinstance(result, dict):
        title, meta = sanitize_seo(result.get("title",""), result.get("meta",""))
        # final check for banned tokens
        if any(t.lower() in (title+meta).lower() for t in ["donate","donation","fundrais","support"]):
            # fallback
            title, meta = heuristic_title_from_content(main_text)
    else:
        # fallback if LLM failed
        title, meta = heuristic_title_from_content(main_text)

    # 4) apply fixes to HTML
    if out_fixed_path:
        if soup.title:
            soup.title.string = title
        else:
            new_title = soup.new_tag("title")
            new_title.string = title
            soup.head.append(new_title)
        meta_tag = soup.find("meta", attrs={"name":"description"})
        if meta_tag:
            meta_tag["content"] = meta
        else:
            new_meta = soup.new_tag("meta")
            new_meta["name"] = "description"
            new_meta["content"] = meta
            soup.head.append(new_meta)
        with open(out_fixed_path, "w", encoding="utf-8") as f:
            f.write(str(soup))

    return {"title": title, "meta": meta}
