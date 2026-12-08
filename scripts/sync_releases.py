#!/usr/bin/env python3
"""Obtain a single internally consistent release snapshot; validate the real APK before replacing it.
Uses only the fixed GitHub repository. Never sends the API token to asset download URLs.
"""
import argparse, datetime as dt, hashlib, json, os, re, subprocess, tempfile
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
POLICY=json.loads((ROOT/'release-policy.json').read_text())
REPO=POLICY['repository'];API='https://api.github.com/repos/'+REPO+'/releases';WEB='https://github.com/'+REPO+'/releases'
SEMVER=re.compile(r'v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\Z');HASH=re.compile(r'[a-f0-9]{64}\Z')

def check(ok,msg):
    if not ok:raise ValueError(msg)

def api(path):
    check(path.startswith(API),'Unexpected API URL')
    headers={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'Shuttero-release-sync'}
    if os.environ.get('GITHUB_TOKEN'):headers['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    # GitHub API calls are fixed to the official releases resource.
    with urlopen(Request(path,headers=headers),timeout=30) as resp:return json.load(resp)

def stamp(s):
    check(isinstance(s,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',s),'Missing/invalid published_at');dt.datetime.fromisoformat(s.replace('Z','+00:00'));return s

def stable(r):return r.get('draft') is False and r.get('prerelease') is False and SEMVER.fullmatch(str(r.get('tag_name',''))) is not None

def identity(r):
    check(stable(r),'Not a stable release');tag=r['tag_name'];version=tag[1:];name='Shuttero-'+version+'.apk';pub=stamp(r.get('published_at'))
    check(r.get('html_url')==WEB+'/tag/'+tag,'Unexpected release URL');assets=[a for a in r.get('assets',[]) if a.get('name')==name and a.get('state')=='uploaded'];check(len(assets)==1,'Expected exactly one named uploaded APK: '+name);a=assets[0];url=WEB+'/download/'+tag+'/'+name;check(a.get('browser_download_url')==url,'APK URL/tag/name mismatch');size=a.get('size');check(type(size) is int and 0<size<=300*1024*1024,'Invalid APK size');dig=a.get('digest');check(not dig or (isinstance(dig,str) and dig.startswith('sha256:') and HASH.fullmatch(dig[7:])),'Unrecognized asset digest');check(type(r.get('id')) is int and type(a.get('id')) is int,'Missing asset/release ID')
    return {'version':version,'tag':tag,'publishedAt':pub,'assetId':a['id'],'releaseId':r['id'],'apkName':name,'sizeBytes':size,'apkUrl':url,'releaseUrl':r['html_url'],'digest':dig,'assetUpdatedAt':a.get('updated_at')}

def verify_apk(meta,path,apksigner,aapt2):
    size=path.stat().st_size;check(size==meta['sizeBytes'],'APK byte size differs from GitHub asset');h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    sha=h.hexdigest();check(not meta['digest'] or meta['digest']=='sha256:'+sha,'GitHub asset digest differs from downloaded APK');
    if meta['version']==POLICY['firstVersion']:check(sha==POLICY['initialApkSha256'],'First public APK changed unexpectedly')
    def run(*cmd):return subprocess.run(cmd,check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120).stdout
    signed=run(apksigner,'verify','--verbose','--print-certs',str(path));certs=re.findall(r'^Signer #\d+ certificate SHA-256 digest:\s*([a-fA-F0-9]{64})\s*$',signed,re.M);check(len(certs)==1,'Expected exactly one verified signer certificate');cert=certs[0].lower();check(cert in POLICY['allowedSigningCertificates'],'APK signer is not an approved certificate; review signing change before publication')
    badging=run(aapt2,'dump','badging',str(path));pkg=re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'",badging,re.M);minimum=re.search(r"^(?:minSdkVersion|sdkVersion):'(\d+)'",badging,re.M);target=re.search(r"^targetSdkVersion:'(\d+)'",badging,re.M);check(pkg and minimum and target,'Cannot read APK manifest');check(pkg[1]==POLICY['applicationId'],'Wrong Android application ID');check(pkg[3]==meta['version'],'APK manifest versionName differs from release tag');check('application-debuggable' not in badging,'Debuggable APK is not a production release');
    return {'sha256':sha,'certificateSha256':cert,'versionCode':int(pkg[2]),'minSdk':int(minimum[1]),'targetSdk':int(target[1]),'applicationId':pkg[1],'buildType':'Production Release'}

def download(meta,path):
    req=Request(meta['apkUrl'],headers={'User-Agent':'Shuttero-release-sync','Accept':'application/octet-stream'})
    with urlopen(req,timeout=90) as res, path.open('wb') as f:
        check(urlsplit(res.geturl()).scheme=='https','APK redirected to non-HTTPS');size=0
        while True:
            block=res.read(1024*1024)
            if not block:break
            size+=len(block);check(size<=meta['sizeBytes'],'Download larger than declared');f.write(block)
        check(size==meta['sizeBytes'],'Incomplete APK download')

def notes_for(r,first):
    version=r['tag_name'][1:];title=str(r.get('name') or 'Shuttero '+version)
    if version==POLICY['firstVersion']:return first
    body=str(r.get('body') or '')
    # Optional explicit localized sections in future releases. Otherwise display original notes in both languages.
    loc=re.fullmatch(r'\s*<!--\s*ru\s*-->\s*(.*?)\s*<!--\s*en\s*-->\s*(.*?)\s*',body,re.S|re.I);notes={'ru':loc[1],'en':loc[2]} if loc else {'ru':body,'en':body}
    return {'version':version,'publishedAt':stamp(r['published_at']),'title':{'ru':title,'en':title},'notes':notes,'url':r['html_url']}

def sync(fetch,download_fn,verify_fn,initial):
    latest=fetch(API+'/latest');m=identity(latest);items=[]
    for page in range(1,101):
        rows=fetch(API+f'?per_page=100&page={page}');check(isinstance(rows,list),'Invalid release history');items.extend(rows)
        if len(rows)<100:break
    else:raise ValueError('Release pagination limit reached')
    history=[x for x in items if stable(x)];check(any(x.get('id')==latest['id'] and identity(x)==m for x in history),'Latest release differs from the history snapshot');first_rows=[x for x in history if x.get('id')==POLICY['firstReleaseId']];check(len(first_rows)==1,'First release no longer present');check(first_rows[0].get('tag_name')=='v'+POLICY['firstVersion'] and stamp(first_rows[0].get('published_at'))==POLICY['firstPublishedAt'],'First-release date or tag changed; refuse to reset timer');
    # Stable entries in history must refer to a public official release URL. Latest APK is independently verified.
    ids=set();valid=[]
    for item in history:
        check(item['tag_name'] not in ids,'Duplicate stable release tag');ids.add(item['tag_name']);identity(item);valid.append(item)
    check(m['publishedAt']>=POLICY['firstPublishedAt'],'Unexpected release before pinned first publication')
    # Prevent a rollback below the baseline if a maintainer accidentally sets an earlier release as latest.
    check(tuple(map(int,m['version'].split('.'))) >= tuple(map(int,initial['download']['version'].split('.'))),'Latest tag is older than baseline')
    cache_dir = os.environ.get('SHUTTERO_APK_CACHE')
    cached = None

    if cache_dir and m.get('digest'):
        folder = Path(cache_dir)
        folder.mkdir(parents=True, exist_ok=True)
        cached = folder / (
            str(m['assetId']) + '-' + m['digest'][7:] + '.apk'
        )

    if cached is not None and cached.is_file():
        print('APK cache HIT: verifying cached APK')
        verified = verify_fn(m, cached)
    else:
        print('APK cache MISS: downloading APK')
        with tempfile.TemporaryDirectory(
            dir=cached.parent if cached is not None else None
        ) as d:
            path = Path(d) / m['apkName']
            download_fn(m, path)
            verified = verify_fn(m, path)
            if cached is not None:
                os.replace(path, cached)

    # Re-read official latest after transfer to detect release/asset changes during verification.
    check(identity(fetch(API+'/latest'))==m,'Latest release or APK changed while verifying; retry')
    result=dict(m);result.pop('digest');result.pop('assetUpdatedAt');result.update(verified)
    first=next(x for x in initial['releases'] if x['version']==POLICY['firstVersion']);return {'schema':1,'firstPublishedAt':POLICY['firstPublishedAt'],'download':result,'releases':sorted([notes_for(x,first) for x in valid],key=lambda x:x['publishedAt'],reverse=True)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--apksigner',default='apksigner');p.add_argument('--aapt2',default='aapt2');p.add_argument('--baseline',type=Path,default=ROOT/'release-state.json');a=p.parse_args();initial=json.loads(a.baseline.read_text());result=sync(api,download,lambda m,p:verify_apk(m,p,a.apksigner,a.aapt2),initial);a.output.parent.mkdir(parents=True,exist_ok=True)
    # Atomic write; on failures do not replace the previous snapshot.
    with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=a.output.parent,delete=False) as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n');temp=f.name
    os.replace(temp,a.output);print('Validated',result['download']['apkName'],result['download']['sha256'])
if __name__=='__main__':main()
