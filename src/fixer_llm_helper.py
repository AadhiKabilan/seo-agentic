# fixer_llm_helper.py
from ollama import chat
import json, textwrap, time

LLM_MODEL = "llama2:7b"
MAX_RETRIES = 2
TIMEOUT_SEC = 60  # Ollama CLI/socket uses internal timeout, but keep try/except

def llm_generate_title_meta(content_snippet, max_tokens=120):
    prompt = textwrap.dedent(f"""
    You are an SEO assistant.

    Task:
    Generate SEO metadata for the given page content.

    Constraints:
    - Return ONLY a valid JSON object with keys: title, meta
    - Title: <= 60 characters, 6-10 words
    - Meta description: <= 155 characters, 1-2 sentences
    - Do NOT include donation, fundraising, pricing, or call-to-action language.
    - Do NOT add emojis or extra commentary.
    - Focus on the main topic of the content; ignore banners and donation text.

    Content (trimmed):
    {content_snippet}

    Return only JSON.
    """).strip()

    attempt = 0
    while attempt <= MAX_RETRIES:
        attempt += 1
        try:
            response = chat(model=LLM_MODEL, messages=[{"role":"user","content":prompt}])
            raw = response.message.content.strip()
            # Try to parse JSON substring robustly
            start = raw.find('{')
            end = raw.rfind('}') + 1
            json_text = raw[start:end] if start != -1 and end != -1 else raw
            data = json.loads(json_text)
            # basic sanity
            if "title" in data and "meta" in data:
                return data
        except Exception as e:
            # longer debug: print(e)
            time.sleep(1)
            continue
    # If LLM fails or returns invalid JSON, return None so caller can fallback
    return None
