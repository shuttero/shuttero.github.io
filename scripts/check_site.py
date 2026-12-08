#!/usr/bin/env python3
"""Check static assets, canonical/alternate links and release consistency in deployable output."""
import json,sys,re,posixpath
from pathlib import Path
from urllib.parse import urlsplit,unquote
from bs4 import BeautifulSoup as B
from xml.etree import ElementTree as ET
root=Path(sys.argv[1]).resolve();state=json.loads((root/'release-state.json').read_text());release=state['download'];base='https://shuttero.github.io/';errors=[];count=0
for page in root.rglob('*.html'):
    s=B(page.read_text(),'html.parser');rel=page.relative_to(root).as_posix();count+=1
    canon=s.select_one('link[rel=canonical]');assert canon and canon['href'].startswith(base),rel
    assert s.select_one('meta[name=robots]')['content']=='index, follow',rel
    assert {x.get('hreflang') for x in s.select('link[rel=alternate]')}=={'ru','en','x-default'},rel
    for n in s.select('[src],[href]'):
        attr='src' if n.has_attr('src') else 'href';v=n[attr];p=urlsplit(v)
        if not v or p.scheme or v.startswith('//'):continue
        target=page if not p.path else (page.parent/unquote(p.path)).resolve()
        if target.is_dir():target=target/'index.html'
        if not target.is_file():errors.append((rel,v,'missing'))
        elif p.fragment and target.suffix=='.html':
            other=s if target==page else B(target.read_text(),'html.parser')
            if not other.find(id=p.fragment):errors.append((rel,v,'missing anchor'))
    if rel in ('index.html','en/index.html'):
        assert s.select_one('#releaseButton')['href']==release['apkUrl'] and s.select_one('#releaseOfficial')['href']==release['releaseUrl']
        for selector,key in [('#releaseVersion','version'),('#releaseSha','sha256'),('#releaseCert','certificateSha256'),('#releaseFilename','apkName')]:assert s.select_one(selector).get_text(strip=True)==release[key],(rel,key)
        schema=json.loads(s.select_one('#app-schema').string);assert schema['softwareVersion']==release['version'] and schema['downloadUrl']==release['apkUrl']
        assert len(s.select('img[data-screen][src]'))>0
    if rel in ('updates.html','en/updates.html'):
        assert s.select_one('#journalDate time')['datetime']==state['firstPublishedAt']
        assert s.select_one('#journalEntries .journal-entry')
    assert 'https://github.com/ShutterLab' not in str(s),rel
    assert not re.search(r'noindex|nofollow|Релиз готовится|публичный релиз готовится|Скачивание пока недоступно|Release in preparation|public release in preparation|Download not available yet|Результаты симулированы',str(s),re.I),rel
if errors:
    print(*errors,sep='\n');sys.exit(1)
ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'};urls=ET.parse(root/'sitemap.xml').findall('.//s:loc',ns);assert len(urls)==count-2
for x in urls:
    v=x.text.removeprefix(base);assert (root/(v+'index.html' if not v or v.endswith('/') else v)).is_file(),v
assert (root/'robots.txt').read_text().startswith('User-agent: *\nAllow: /');print(f'{count} HTML pages: local links, anchors, metadata, release fields and sitemap passed.')
