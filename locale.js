(() => {
'use strict';
const root=document.documentElement, script=document.currentScript, site=new URL('.',script.src||document.baseURI), initial=new URL(document.baseURI), route=root.dataset.route;
if(!route)return;
const anchors=[];
function local(value){if(!value||value.startsWith('#')||/^[a-z][a-z\d+.-]*:|^\/\//i.test(value))return null;const u=new URL(value,initial);if(!u.href.startsWith(site.href))return null;return u;}
// Freeze static asset URLs before changing the address. Hash-only links remain in-page.
for(const n of document.querySelectorAll('[src],link[href]')){const attr=n.hasAttribute('src')?'src':'href',u=local(n.getAttribute(attr));if(u)n.setAttribute(attr,u.href);}
for(const a of document.querySelectorAll('a[href]')){const u=local(a.getAttribute('href'));if(!u)continue;let p=u.pathname.slice(site.pathname.length).replace(/^en\//,'');if(!p||p.endsWith('/'))p+='index.html';if(p==='privacy-app.html')p='legal/privacy-app.html';if(p.endsWith('.html'))anchors.push([a,p,u.search,u.hash]);else a.href=u.href;}
function pathFor(lang,p){return (lang==='en'?'en/':'')+(p==='index.html'?'':p);}
let old=root.dataset.locale;
function apply(){const lang=root.lang==='en'?'en':'ru';for(const [a,p,q,h] of anchors)a.href=new URL(pathFor(lang,p)+q+h,site).href;root.dataset.locale=lang;
if(lang!==old){const next=new URL(pathFor(lang,route)+location.search+location.hash,site);if(/^https?:$/.test(location.protocol)&&next.origin===location.origin){try{history.replaceState(history.state,'',next.href);}catch(e){}}
const canonical='https://shuttero.github.io/'+pathFor(lang,route);document.querySelector('link[rel=canonical]')?.setAttribute('href',canonical);document.querySelector('meta[property="og:url"]')?.setAttribute('content',canonical);document.querySelector('meta[property="og:locale"]')?.setAttribute('content',lang==='en'?'en_US':'ru_RU');for(const selector of ['meta[property="og:image"]','meta[name="twitter:image"]'])document.querySelector(selector)?.setAttribute('content','https://shuttero.github.io/assets/brand/social-'+lang+'.jpg');}
old=lang;}
apply();new MutationObserver(apply).observe(root,{attributes:true,attributeFilter:['lang']});
})();
