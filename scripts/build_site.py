#!/usr/bin/env python3
"""Render both static locales from the approved site's shells and one atomic release snapshot."""
import argparse, html, json, os, re, shutil, posixpath
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup as B
ROOT=Path(__file__).resolve().parents[1]
BASE='https://shuttero.github.io/'
J={'ru':{'title':'Журнал обновлений','intro':'История публичных выпусков Shuttero для Android.','back':'На главную','since':'С первого выпуска','days':'дни','hours':'часы','minutes':'минуты','seconds':'секунды','versions':'Версии приложения','activeNote':'Время с момента публикации первого выпуска.','release':'Открыть выпуск ↗'},'en':{'title':'Changelog','intro':'The public release history of Shuttero for Android.','back':'Back to home','since':'Since the first release','days':'days','hours':'hours','minutes':'minutes','seconds':'seconds','versions':'App versions','activeNote':'Elapsed time since the first public release.','release':'View release ↗'}}

def js_json(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
def path_for(p,lang):return ('en/' if lang=='en' else '')+p
def public_url(p,lang):return BASE+path_for('' if p=='index.html' else p,lang)
def canonical(p):return 'legal/privacy-app.html' if p=='privacy-app.html' else p

def static_journal(s,state,lang):
    stamp=lambda x:x[:10]+' · '+x[11:19]+' UTC'
    def add(parent,tag,text=None,**attrs):
        n=s.new_tag(tag,attrs=attrs);n.string=text if text is not None else '';parent.append(n);return n
    date=s.select_one('#journalDate');date.clear();add(date,'time',stamp(state['firstPublishedAt']),datetime=state['firstPublishedAt'])
    s.select_one('#journalClockNote').string=J[lang]['activeNote'];s.select_one('#journalDigits')['data-pending']='false'
    # Static date and release history are meaningful with JavaScript off. Clock values are calculated on the device.
    for unit in ('Days','Hours','Minutes','Seconds'):s.select_one('#journal'+unit).string='—'
    entry=s.select_one('#journalEntries');entry.clear()
    for r in sorted(state['releases'],key=lambda x:x['publishedAt'],reverse=True):
        art=add(entry,'article',**{'class':'journal-entry'});meta=add(art,'div',**{'class':'journal-entry-meta'});body=add(art,'div',**{'class':'journal-entry-body'});add(meta,'h3','v'+r['version'].removeprefix('v'));add(meta,'time',stamp(r['publishedAt']),**{'class':'journal-date','datetime':r['publishedAt']})
        if r.get('title',{}).get(lang):add(body,'h3',r['title'][lang])
        if r.get('description',{}).get(lang):add(body,'p',r['description'][lang])
        if r.get('changes',{}).get(lang):
            ul=add(body,'ul')
            for c in r['changes'][lang]:add(ul,'li',c)
        if r.get('notes',{}).get(lang):
            add(body,'p','Описание выпуска из GitHub:' if lang=='ru' else 'Release notes from GitHub:');add(body,'p',r['notes'][lang],style='white-space:pre-wrap;overflow-wrap:anywhere')
        add(body,'a',J[lang]['release'],href=r['url'],target='_blank',rel='noopener noreferrer')

def main():
    p=argparse.ArgumentParser();p.add_argument('--state',type=Path,default=ROOT/'release-state.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();assert not out.exists(),f'Output already exists: {out}'
    state=json.loads(a.state.read_text());r=state['download'];policy=json.loads((ROOT/'release-policy.json').read_text());assert state['firstPublishedAt']==policy['firstPublishedAt'];assert r['certificateSha256'] in policy['allowedSigningCertificates'];assert r['applicationId']==policy['applicationId'];assert re.fullmatch('[a-f0-9]{64}',r['sha256']);assert r['tag']=='v'+r['version'];assert r['apkName']=='Shuttero-'+r['version']+'.apk';assert r['apkUrl']==f"https://github.com/{policy['repository']}/releases/download/{r['tag']}/{r['apkName']}";assert r['releaseUrl']==f"https://github.com/{policy['repository']}/releases/tag/{r['tag']}";assert any(x['version']==r['version'] and x['url']==r['releaseUrl'] for x in state['releases'])
    out.mkdir(parents=True);shutil.copytree(ROOT/'assets',out/'assets');
    for name in ('site.css','site.js','catalog.js','catalog.json','legal.js','journal.js','locale.js','favicon.ico','.nojekyll'):shutil.copy2(ROOT/name,out/name)
    (out/'release-state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n');(out/'release-download.js').write_text('window.SHUTTERO_DOWNLOAD = '+js_json(r)+';\n');(out/'releases.js').write_text('window.SHUTTERO_FIRST_PUBLISHED_AT = '+js_json(state['firstPublishedAt'])+';\nwindow.SHUTTERO_RELEASES = '+js_json(state['releases'])+';\n')
    words=json.loads(re.search(r'const words=(\{.*?\});\n',(ROOT/'site.js').read_text()).group(1));paths=sorted(ROOT.glob('*.html'))+sorted((ROOT/'legal').glob('*.html'));localpages={x.relative_to(ROOT).as_posix() for x in paths};urls=[]
    for f in paths:
        src=f.relative_to(ROOT).as_posix();cp=canonical(src)
        for lang in ('ru','en'):
            dest=path_for(src,lang);s=B(f.read_text(),'html.parser');s.html['lang']=lang;s.html['data-locale']=lang;s.html['data-route']=cp
            from contact_links import add_contacts
            add_contacts(s,src)
            for n in s.select('[data-i]'):
                k=n['data-i'];n.string=words[lang].get(k,n.get_text())
            for n in s.select('[data-placeholder]'):n['placeholder']=words[lang].get(n['data-placeholder'],'')
            for n in s.select('[data-j]'):
                k=n['data-j'];n.string=J[lang].get(k,n.get_text())
            for n in s.select('[data-ru][data-en]'):n.string=n['data-'+lang]
            for n in s.select('[data-legal-language]'):
                if n['data-legal-language']==lang:n.attrs.pop('hidden',None)
                else:n['hidden']=''
            for n in s.select('#language,#journalLanguage,[data-legal-lang]'):n.string='EN' if lang=='ru' else 'RU';n['aria-label']='Switch to English' if lang=='ru' else 'Переключить на русский'
            if src=='index.html':
                values={'releaseBuild':r['buildType'],'releaseCompatibility':('Android '+{28:'9',29:'10',30:'11',31:'12',32:'12L',33:'13',34:'14',35:'15',36:'16'}.get(r['minSdk'],f'API {r["minSdk"]}')+f'+ (API {r["minSdk"]}+)'),'releaseVersion':r['version'],'releaseSize':f'{r["sizeBytes"]/1048576:.2f}'.replace('.',',' if lang=='ru' else '.')+(' МиБ' if lang=='ru' else ' MiB'),'releaseFilename':r['apkName'],'releaseVersionCode':str(r['versionCode']),'releaseTargetSdk':str(r['targetSdk']),'releaseAppId':r['applicationId'],'releaseSha':r['sha256'],'releaseCert':r['certificateSha256']}
                for ident,val in values.items():s.select_one('#'+ident).string=val
                s.select_one('#releaseButton')['href']=r['apkUrl'];s.select_one('#releaseOfficial')['href']=r['releaseUrl'];s.select_one('[data-i=releaseStatus]').string='Shuttero '+r['version'];s.select_one('[data-i=availability]').string=f'Android · v{r["version"]} · '+('бесплатно' if lang=='ru' else 'free')
                for code in s.select('[data-apk-command]'):code.string=code['data-apk-command'].format(apk=r['apkName'])
                for img in s.select('img[data-screen]'):
                    img['src']=f'assets/screens/{img["data-screen"]}-paper-{lang}.webp'
                # Preserve native language switching, initial static indexability and image fallbacks.
                schema={'@context':'https://schema.org','@type':'SoftwareApplication','name':'Shuttero','url':public_url('index.html',lang),'inLanguage':lang,'applicationCategory':'PhotographyApplication','operatingSystem':values['releaseCompatibility'],'softwareVersion':r['version'],'downloadUrl':r['apkUrl'],'fileSize':values['releaseSize'],'datePublished':state['firstPublishedAt'],'offers':{'@type':'Offer','price':0,'priceCurrency':'USD'},'description':words[lang]['lead']}
                for old in s.select('script#app-schema'):old.decompose()
                tag=s.new_tag('script',attrs={'type':'application/ld+json','id':'app-schema'});tag.string=js_json(schema);s.head.append(tag)
            if src=='updates.html':static_journal(s,state,lang)
            # Keep approved legal text unchanged; resolve its effective-date trigger as separate factual metadata.
            for old in s.select('[data-effective-release]'):old.decompose()
            if s.select_one('.legal-source'):
                for sect in s.select('.legal-source[data-source]'):
                    l=sect.find_parent(attrs={'data-legal-language':True})['data-legal-language'];firstp=sect.find('p');n=s.new_tag('p',attrs={'class':'small','data-effective-release':''});n.append('Дата первого публичного релиза: ' if l=='ru' else 'First public release: ');time=s.new_tag('time',datetime=state['firstPublishedAt']);time.string='09.12.2026 · 00:49:00 МСК' if l=='ru' else '8 December 2026 · 21:49:00 UTC';n.append(time);firstp.insert_after(n)
            # Rebase relative paths, retaining both locale routes and sharing original assets.
            for n in s.select('[href],[src]'):
                attr='href' if n.has_attr('href') else 'src';v=n[attr]
                if v=='https://github.com/ShutterLab':n[attr]='https://github.com/shuttero';continue
                if not v or v.startswith('#') or urlsplit(v).scheme or v.startswith('//'):continue
                parts=urlsplit(v);target=posixpath.normpath(posixpath.join(posixpath.dirname(src),parts.path))
                if target in localpages:target=path_for(canonical(target),lang)
                n[attr]=posixpath.relpath(target,posixpath.dirname(dest) or '.')+('?' +parts.query if parts.query else '')+('#'+parts.fragment if parts.fragment else '')
            # Remove old generated metadata; regenerate for actual locale and canonical route.
            for n in s.select('meta[name=robots],link[rel=canonical],link[rel=alternate],meta[property="og:url"],meta[property="og:locale:alternate"]'):n.decompose()
            for old in s.select('script[src]'):
                if old['src'].endswith('/locale.js') or old['src']=='locale.js':old.decompose()
            tag=s.new_tag('script',src=posixpath.relpath('locale.js',posixpath.dirname(dest) or '.'));s.body.append(tag)
            title='Shuttero — '+('Знай свою камеру.' if lang=='ru' else 'Know your camera.') if src=='index.html' else 'Shuttero — '+s.main.h1.get_text(' ',strip=True)
            desc= ('Shuttero — бесплатное приложение Android для проверки выдержек плёночных фотоаппаратов, диагностики затворов и ведения коллекции.' if lang=='ru' else 'Shuttero is a free Android app for film camera shutter speed testing, diagnostics and camera collection management.') if src=='index.html' else J[lang]['intro'] if src=='updates.html' else (s.main.h1.get_text(' ',strip=True)+' — '+('официальный сайт Shuttero.' if lang=='ru' else 'official Shuttero website.'))
            s.title.string=title
            def meta(key,val,attr='name'):
                n=s.find('meta',attrs={attr:key}) or s.new_tag('meta',attrs={attr:key});n['content']=val
                if n.parent is None:s.head.append(n)
            def link(rel,href,**attrs):s.head.append(s.new_tag('link',attrs={'rel':rel,'href':href,**attrs}))
            url=public_url(cp,lang);link('canonical',url)
            for l in ('ru','en','x-default'):link('alternate',public_url(cp,'ru' if l=='x-default' else l),hreflang=l)
            meta('description',desc);meta('robots','index, follow');meta('og:url',url,'property');meta('og:title',title,'property');meta('og:description',desc,'property');meta('og:locale','ru_RU' if lang=='ru' else 'en_US','property');meta('og:locale:alternate','en_US' if lang=='ru' else 'ru_RU','property');meta('og:image',BASE+'assets/brand/social-'+lang+'.jpg','property');meta('og:image:alt','Shuttero — '+('Знай свою камеру.' if lang=='ru' else 'Know your camera.'),'property');meta('twitter:title',title);meta('twitter:description',desc);meta('twitter:image',BASE+'assets/brand/social-'+lang+'.jpg');meta('twitter:card','summary_large_image')
            dst=out/dest;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(str(s),encoding='utf-8');
            if src==cp:urls.append((src,lang,url))
    ns='http://www.sitemaps.org/schemas/sitemap/0.9';xhtml='http://www.w3.org/1999/xhtml';ET.register_namespace('',ns);ET.register_namespace('xhtml',xhtml);tree=ET.Element('{'+ns+'}urlset')
    for p,l,u in urls:
        entry=ET.SubElement(tree,'{'+ns+'}url');ET.SubElement(entry,'{'+ns+'}loc').text=u
        for alt in ('ru','en','x-default'):ET.SubElement(entry,'{'+xhtml+'}link',rel='alternate',hreflang=alt,href=public_url(p,'ru' if alt=='x-default' else alt))
    ET.ElementTree(tree).write(out/'sitemap.xml',encoding='utf-8',xml_declaration=True);(out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+BASE+'sitemap.xml\n');print(f'Built {len(urls)} canonical localized pages, {len(paths)*2} total pages.')
if __name__=='__main__':main()
