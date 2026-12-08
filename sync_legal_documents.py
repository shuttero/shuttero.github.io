#!/usr/bin/env python3
"""Render editable public Markdown into the existing website shells. Requires mistune and beautifulsoup4.
Run from any directory. Does not publish or alter the Markdown. The standalone preview is not regenerated.
"""
from pathlib import Path
from bs4 import BeautifulSoup as B
import mistune
root=Path(__file__).resolve().parent
md=mistune.create_markdown(escape=True,plugins=['table','url'])
for path in sorted(root.glob('*.html'))+sorted((root/'legal').glob('*.html')):
    s=B(path.read_text(encoding='utf-8'),'html.parser')
    sections=s.select('.legal-source[data-source]')
    if not sections:continue
    for section in sections:
        name=section['data-source'];lang=section.find_parent(attrs={'data-legal-language':True})['data-legal-language']
        raw=(root/'legal-source'/lang/(name+'.md')).read_text(encoding='utf-8');t=B(md(raw),'html.parser')
        for h in t.select('h1,h2,h3'):h.name={'h1':'h2','h2':'h3','h3':'h4'}[h.name]
        headings=t.select('h3,h4');toc=[]
        for i,h in enumerate(headings,1):
            ident=f'{name.lower()}-{lang}-{i}';h['id']=ident;h['tabindex']='-1';toc.append((ident,h.get_text()))
        if toc:
            det=t.new_tag('details',attrs={'class':'legal-toc'});su=t.new_tag('summary');su.string='Содержание' if lang=='ru' else 'Contents';det.append(su);nav=t.new_tag('nav',attrs={'aria-label':su.string});det.append(nav)
            for ident,label in toc:
                a=t.new_tag('a',href='#'+ident,attrs={'data-legal-anchor':ident});a.string=label;nav.append(a)
            headings[0].insert_before(det)
        section.clear()
        for child in list(t.contents):section.append(child)
        email='vladislavovicsemen721@gmail.com'
        for node in list(section.find_all(string=True)):
            if node.parent.name in ['a','code','pre']:continue
            if email in str(node):
                parts=str(node).split(email);nodes=[]
                for i,part in enumerate(parts):
                    if part:nodes.append(part)
                    if i<len(parts)-1:
                        a=s.new_tag('a',href='mailto:'+email);a.string=email;nodes.append(a)
                node.replace_with(*nodes)
    path.write_text(str(s),encoding='utf-8')
print('Public legal pages synchronized. Review both languages before release.')
