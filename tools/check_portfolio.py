"""Read-only availability check. Run against live GitHub Pages after deployment."""
import re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urlsplit
BASE = 'https://rammyjo.github.io/rammartinez'
class Links(HTMLParser):
    def __init__(self): super().__init__(); self.items=set()
    def handle_starttag(self, tag, attrs):
        values=dict(attrs)
        if tag=='a' and values.get('href','').startswith('https://'):
            url=values['href'].split('#')[0]
            if url: self.items.add(url)
def req(url, read=False):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent':'RamPortfolioLinkCheck/1.0'}),timeout=14) as response:
            return url,response.status,response.read().decode('utf-8','replace') if read else ''
    except Exception as exc: return url,str(exc),''
if __name__=='__main__':
    failures=0
    work = req(BASE+'/work/',True)
    parser=Links(); parser.feed(work[2])
    expected={'case-chess','case-serve','case-denta'}
    missing={item for item in expected if ('id="'+item+'"') not in work[2]}
    if missing: print('Missing Work sections:', ', '.join(sorted(missing))); failures+=1
    urls=sorted(parser.items | {BASE+'/',BASE+'/work/',BASE+'/contact/',BASE+'/assets/portfolio-preview.png',
                                  *(BASE+'/assets/'+name for name in ('case-chess.webp','case-serve.webp','case-denta.webp'))})
    with ThreadPoolExecutor(max_workers=8) as pool:
        for url,status,_ in pool.map(req,urls):
            print(status,url)
            if status!=200: failures+=1
    sys.exit(bool(failures))

