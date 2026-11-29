"""Snapshot official D reference pages; retain HTML, readable text, and provenance."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1] / 'environment' / 'docs'
ROOT.mkdir(parents=True, exist_ok=True)
BASE = 'https://dlang.org/spec/'

def get(url):
    return urlopen(Request(url, headers={'User-Agent': 'CS329Z-assignment-reference'}), timeout=45).read()

class Readable(HTMLParser):
    def __init__(self):
        super().__init__(); self.depth=0; self.parts=[]; self.skip=0
    def handle_starttag(self, tag, attrs):
        if tag=='div' and dict(attrs).get('id')=='content': self.depth=1; return
        if not self.depth: return
        if tag=='div': self.depth+=1
        if tag in ('script','style'): self.skip+=1
        if tag in ('p','div','br','pre','li','tr','h1','h2','h3','h4','dt','dd'): self.parts.append('\n')
        if tag=='td': self.parts.append(' | ')
    def handle_endtag(self,tag):
        if not self.depth:return
        if tag in ('script','style'): self.skip-=1
        if tag in ('p','div','pre','li','tr','h1','h2','h3','h4','dt','dd'): self.parts.append('\n')
        if tag=='div':self.depth-=1
    def handle_data(self,data):
        if self.depth and not self.skip:self.parts.append(data.replace('\x00',''))

first=get(BASE+'arrays.html')
links={urlsplit(urljoin(BASE+'arrays.html',m)).path.rsplit('/',1)[-1]
       for m in re.findall(r'href=["\']([^"\']+)',first.decode())
       if urlsplit(urljoin(BASE+'arrays.html',m)).path.startswith('/spec/')
       and urlsplit(urljoin(BASE+'arrays.html',m)).path.endswith('.html')}
links.add('spec.html')

def save(name):
    url=BASE+name
    try:
        data=first if name=='arrays.html' else get(url)
    except Exception:
        data=get(url+'?offline-reference=1')
    (ROOT/name).write_bytes(data)
    p=Readable();p.feed(data.decode())
    body=''.join(p.parts).replace('\r\n','\n').replace('\r','\n')
    body='\n'.join(line.rstrip() for line in body.splitlines())
    body=re.sub(r'\n(?:[ \t]*\n)+','\n\n',body).strip()
    if len(body)<200:raise RuntimeError('No reference content: '+name)
    (ROOT/Path(name).with_suffix('.txt')).write_text('Official D language reference\nSource: '+url+'\n\n'+body+'\n')
    return {'file':name,'url':url,'sha256':sha256(data).hexdigest(),'bytes':len(data)}

records=[]
with ThreadPoolExecutor(max_workers=5) as pool:
    for record in pool.map(save,sorted(links)):
        records.append(record);print(record['file'],record['bytes'],flush=True)
license_url='https://raw.githubusercontent.com/dlang/dlang.org/da34ce20bd0ce4e045335c299ac613c04f983f23/LICENSE.txt'
(ROOT/'LICENSE.txt').write_bytes(get(license_url))
(ROOT/'manifest.json').write_text(json.dumps({'download_date':'2026-11-23','license_url':license_url,'pages':records},indent=2)+'\n')
print('Saved',len(records),'official reference pages.')
