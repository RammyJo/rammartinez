"""Regenerate the section entry pages and sitemap from the root index.html."""
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
BASE = "https://rammyjo.github.io/rammartinez/"
PAGES = {
    "about": ("About Ram Martinez | Faith, Family, and Work",
              "Get to know Ram Martinez, his family, and the faith and priorities behind his work."),
    "ministry": ("Faith and Ministry | Ram Martinez",
                 "Explore how Ram Martinez serves through church, discipleship, worship, and practical ministry work."),
    "skills": ("Skills and Experience | Ram Martinez",
               "See Ram Martinez’s skills in web development, operations, communication, and creative service, with examples from his projects."),
    "work": ("Featured work and case studies | Ram Martinez",
             "See how Ram Martinez built tournament registration for Chess United, volunteer signup for Champions Serve, and an appointment-system preview for Luminous Dental Wellness."),
    "contact": ("Contact Ram Martinez | First Things First Digital Solutions",
                "Get in touch about a business website, appointment system, registration tool, or workflow project.")
}
source = (ROOT / "index.html").read_text()
for slug, (title, description) in PAGES.items():
    entry = "get-to-know-me" if slug == "about" else slug
    html = source.replace('<html lang="en" data-theme="light">', f'<html lang="en" data-theme="light" data-entry="{entry}">')
    html = re.sub(r'<title>[^<]+</title>', f'<title>{title}</title>', html, count=1)
    for attr, prop, value in [('name','description',description), ('property','og:description',description),
                              ('property','og:title',title), ('property','og:url',BASE + slug + '/')]:
        pattern = f'<meta {attr}="{prop}" content="[^"]*">'
        html = re.sub(pattern, f'<meta {attr}="{prop}" content="{value}">', html, count=1)
    html = html.replace(f'<link rel="canonical" href="{BASE}">', f'<link rel="canonical" href="{BASE}{slug}/">')
    html = re.sub(r'((?:src|href)=")assets/', r'\1../assets/', html)
    html = re.sub(r'<section class="page(?: home-page)?" data-page="([^"]+)" aria-labelledby="([^"]+)"(?: hidden)?>',
                  lambda m: f'<section class="page{(" home-page" if m[1] == "home" else "")}" data-page="{m[1]}" aria-labelledby="{m[2]}"{(" hidden" if m[1] != entry else "")}>', html)
    html = html.replace(f'<html lang="en"', '<!-- Generated from root index.html by tools/build_routes.py. -->\n<html lang="en"', 1)
    folder = ROOT / slug
    folder.mkdir(exist_ok=True)
    (folder / "index.html").write_text(html)


paths = ["", *(slug + "/" for slug in PAGES)]
(ROOT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f"  <url><loc>{BASE}{path}</loc></url>\n" for path in paths)
    + "</urlset>\n"
)
