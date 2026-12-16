"""Regenerate /work/ and /contact/ after editing the root index.html."""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
BASE = "https://rammyjo.github.io/rammartinez/"
PAGES = {
    "work": ("Featured work and case studies | Ram Martinez",
             "See how Ram Martinez built tournament registration for Chess United, volunteer signup for Champions Serve, and appointment requests for Denta Cure."),
    "contact": ("Contact Ram Martinez | First Things First Digital Solutions",
                "Get in touch about a business website, appointment system, registration tool, or workflow project.")
}
source = (ROOT / "index.html").read_text()
for slug, (title, description) in PAGES.items():
    html = source.replace('<html lang="en" data-theme="light">', f'<html lang="en" data-theme="light" data-entry="{slug}">')
    html = re.sub(r'<title>[^<]+</title>', f'<title>{title}</title>', html, count=1)
    for attr, prop, value in [('name','description',description), ('property','og:description',description),
                              ('property','og:title',title), ('property','og:url',BASE + slug + '/')]:
        pattern = f'<meta {attr}="{prop}" content="[^"]*">'
        html = re.sub(pattern, f'<meta {attr}="{prop}" content="{value}">', html, count=1)
    html = html.replace(f'<link rel="canonical" href="{BASE}">', f'<link rel="canonical" href="{BASE}{slug}/">')
    html = re.sub(r'((?:src|href)=")assets/', r'\1../assets/', html)
    html = re.sub(r'<section class="page(?: home-page)?" data-page="([^"]+)" aria-labelledby="([^"]+)"(?: hidden)?>',
                  lambda m: f'<section class="page{(" home-page" if m[1] == "home" else "")}" data-page="{m[1]}" aria-labelledby="{m[2]}"{(" hidden" if m[1] != slug else "")}>', html)
    html = html.replace(f'<html lang="en"', '<!-- Generated from root index.html by tools/build_routes.py. -->\n<html lang="en"', 1)
    for route in ("home", "get-to-know-me", "ministry", "skills"):
        html = html.replace(f'href="#/{route}"', f'href="/rammartinez/#/{route}"')
    folder = ROOT / slug
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(html)

