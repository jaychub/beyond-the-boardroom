"""Notify IndexNow only for changed, verified, publicly deployed sitemap pages."""
import argparse, os, json, subprocess, urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path
BASE="https://straneko.com/"
KEY="688669f6630240ff9f42a1a588f8a51c"
def git(*args):
    return subprocess.check_output(["git",*args],text=True).strip()
def sitemap(raw, base=BASE):
    urls=set()
    for n in ET.fromstring(raw).findall(".//{*}loc"):
        url=n.text or ""
        if not url.startswith(base): raise ValueError("URL outside website")
        p=urllib.parse.urlsplit(url)
        if p.query or p.fragment or "%" in p.path or ".." in p.path.split("/"): raise ValueError("Unsafe URL")
        urls.add(url)
    return urls
def path_for(url):
    p=url[len(BASE):]
    return p+"index.html" if not p or p.endswith("/") else p
def changed_urls(old,new,paths):
    # Shared public assets affect every page. Ignore changes to tooling and docs.
    shared=any(p.startswith("assets/") for p in paths)
    return sorted((old-new)|{u for u in new if u not in old or shared or path_for(u) in paths})
def get(url,token=None):
    headers={"User-Agent":"Straneko-IndexNow/1.0","Cache-Control":"no-cache"}
    if token: headers.update({"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=15) as r:
        if r.geturl()!=url and not r.geturl().startswith(BASE): raise ValueError("Unexpected redirect")
        return r.read()
def deployed():
    api="https://api.github.com/repos/jaychub/beyond-the-boardroom/deployments"
    token=os.environ["GH_TOKEN"]
    rows=json.loads(get(api+"?environment=github-pages&per_page=30",token))
    good=[]
    for row in rows:
        statuses=json.loads(get(api+"/"+str(row["id"])+"/statuses?per_page=20",token))
        if any(x["state"]=="success" for x in statuses): good.append(row["sha"])
        if len(set(good))>=2: break
    if not good: raise ValueError("No successful Pages deployment found")
    current=good[0]
    if os.environ.get("DEPLOYED_SHA") and current!=os.environ["DEPLOYED_SHA"]: raise ValueError("Deployment superseded")
    if current!=git("rev-parse","HEAD"): raise ValueError("Latest main not yet deployed")
    return current,next((s for s in good if s!=current),None)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--bootstrap',action='store_true',help='Explicit full canonical sitemap submission')
    args=parser.parse_args()
    current,previous=deployed()
    new=sitemap(git("show",current+":sitemap.xml"))
    if args.bootstrap:
        urls=sorted(new)
    else:
        if not previous: raise ValueError("No previous deployment; explicit bootstrap required")
        old_raw=git("show",previous+":sitemap.xml")
        legacy="https://jaychub.github.io/beyond-the-boardroom/"
        try: old=sitemap(old_raw)
        except ValueError:
            sitemap(old_raw,legacy)
            old=set()
        paths=set(git("diff","--name-only",previous,current).splitlines())
        urls=changed_urls(old,new,paths)
    if not urls: print("No changed public pages.");return
    if get(BASE+KEY+".txt").decode().strip()!=KEY: raise ValueError("Public key mismatch")
    if sitemap(get(BASE+"sitemap.xml"))!=new: raise ValueError("Live sitemap differs")
    for u in urls:
        if u in new:
            expected=subprocess.check_output(["git","show",current+":"+path_for(u)])
            if get(u)!=expected: raise ValueError("Live page differs from deployed source: "+u)
        else:
            try: get(u)
            except urllib.error.HTTPError as e:
                if e.code not in (404,410): raise
            else: raise ValueError("Removed page still served: "+u)
    payload={"host":"straneko.com","key":KEY,"keyLocation":BASE+KEY+".txt","urlList":urls}
    req=urllib.request.Request("https://api.indexnow.org/indexnow",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=30) as r:
        if r.status not in (200,202): raise ValueError("Unexpected response")
        print("IndexNow accepted",r.status,"URLs:",len(urls))
        print("Acceptance is not proof of indexing.")
if __name__=="__main__":main()
