
# utils_clean.py (or insert into existing utils)
from bs4 import BeautifulSoup

DONATION_KEYWORDS = ["donate", "donation", "fundrais", "support wikipedia", "contribute", "campaign"]

def remove_banner_nodes(html):
    """
    Remove probable banner/notice nodes that contain donation/CTA text.
    Returns cleaned HTML string.
    """
    soup = BeautifulSoup(html, "lxml")

    # Remove common site notice ids/classes & aria banners
    selectors = [
        "#siteNotice", ".mw-banner", ".donate-banner", ".banner",
        "header", "aside", "nav", ".site-banner", ".notification", ".alert"
    ]
    for sel in selectors:
        for el in soup.select(sel):
            try:
                el.decompose()
            except:
                pass

    # Conservative scan: remove any div/section that contains donation keywords
    for tag in soup.find_all(["div", "section", "aside"]):
        txt = tag.get_text(" ", strip=True).lower()
        if any(k in txt for k in DONATION_KEYWORDS):
            try:
                tag.decompose()
            except:
                pass

    return str(soup)
