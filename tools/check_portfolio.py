"""Read-only portfolio checks. No sign-in, inquiry submission or remote mutation."""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen
from xml.etree import ElementTree

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://rammyjo.github.io/rammartinez/").rstrip("/") + "/"
FACEBOOK = "https://www.facebook.com/rammyjo/"
PATHS = ("", "about/", "ministry/", "skills/", "work/", "contact/")
CASE_IDS = {"case-chess", "case-serve", "case-denta"}

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.meta, self.ids, self.links, self.canonicals = {}, set(), set(), set()
        self.feed(html)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "meta" and "content" in attrs:
            self.meta[attrs.get("name") or attrs.get("property")] = attrs["content"]
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.add(attrs.get("href"))

def fetch(url, read=False):
    try:
        with urlopen(Request(url, headers={"User-Agent":"RamPortfolioLinkCheck/1.0"}),timeout=12) as response:
            return response.status,response.read().decode("utf-8") if read else ""
    except HTTPError as error:
        return error.code,""
    except Exception as error:
        return str(error),""

def check():
    descriptions, project_links, failures = set(),set(),[]
    canonical_base = "https://rammyjo.github.io/rammartinez/"
    with ThreadPoolExecutor(max_workers=8) as pool:
        for path,result in zip(PATHS,pool.map(lambda path:fetch(urljoin(BASE,path),True), PATHS)):
            status,html=result
            page=Page(html)
            if status != 200 or page.canonicals != {urljoin(canonical_base,path)}:
                failures.append(f"{path or 'Home'}: HTTP {status} or canonical missing/incorrect")
            description=page.meta.get("description")
            if not description or description in descriptions:
                failures.append(f"{path or 'Home'}: missing or duplicate description")
            descriptions.add(description)
            if path=="work/":
                if not CASE_IDS <= page.ids: failures.append("Work: missing a featured case")
                # Check the actual link on each live card, not just its label.
                for match in re.finditer(r'<(a|article) class="work-card[^"]*"([^>]*)>(.*?)</\1>',html,re.S):
                    _,attrs,body=match.groups()
                    label=re.search(r'<span class="status">([^<]+)</span>',body)
                    if not label:
                        failures.append("Work: project without a status label")
                        continue
                    if not label.group(1).startswith("Live "): continue
                    link=re.search(r'href="([^"]+)"',attrs)
                    if not link:
                        failures.append("Work: project labeled Live without a link")
                    elif link.group(1).startswith("https://"):
                        project_links.add(link.group(1))
                    elif '#case-' in link.group(1):
                        section_id=link.group(1).split('#',1)[1]
                        section=re.search(rf'<article class="case-study" id="{re.escape(section_id)}">(.*?)</article>',html,re.S)
                        live=re.search(r'href="(https://[^"]+)"[^>]*>Visit live site',section.group(1)) if section else None
                        if live: project_links.add(live.group(1))
                        else: failures.append(f"Work: {section_id} has no live demo URL")
                    else: failures.append("Work: unrecognized live project link")
                # Include selected public code repositories, without probing private projects.
                project_links.update(link for link in page.links if link.startswith("https://github.com/"))
            if path=="contact/":
                if not re.search(r'<a class="btn btn-primary" href="'+re.escape(FACEBOOK)+r'"[^>]*>Contact me on Facebook</a>',html):
                    failures.append("Contact: approved Facebook CTA missing or changed")
                else:
                    print("Contact: approved Facebook handoff is present. Inbox delivery is a separate, manual check.")
        status,sitemap=fetch(urljoin(BASE,"sitemap.xml"),True)
        try:
            urls={node.text for node in ElementTree.fromstring(sitemap).findall(".//{*}loc")}
            if urls != {urljoin(canonical_base,p) for p in PATHS}: failures.append("Sitemap: route mismatch")
        except ElementTree.ParseError:
            failures.append(f"Sitemap: unreadable (HTTP {status})")
        for url,result in zip(sorted(project_links),pool.map(fetch,sorted(project_links))):
            status,_=result
            print(status,url)
            if status != 200: failures.append(f"Review live link/status: {url} ({status})")
    for failure in failures: print(failure,file=sys.stderr)
    return bool(failures)

if __name__=="__main__":
    sys.exit(check())
