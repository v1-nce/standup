import urllib.request, json, sys
def get(u):
    req=urllib.request.Request(u, headers={"User-Agent":"Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8","replace")
def blob(path, ref="main", repo="jsdom/jsdom"):
    page=get(f"https://github.com/{repo}/blob/{ref}/{path}")
    key='"rawLines":['
    i=page.find(key)
    if i<0: raise SystemExit(f"no rawLines in {path}")
    start=i+len(key)-1
    depth=0; instr=False; esc=False
    for j in range(start, len(page)):
        c=page[j]
        if instr:
            if esc: esc=False
            elif c=="\\": esc=True
            elif c=='"': instr=False
            continue
        if c=='"': instr=True
        elif c=="[": depth+=1
        elif c=="]":
            depth-=1
            if depth==0:
                return json.loads(page[start:j+1])
    raise SystemExit("unbalanced")
if __name__=="__main__":
    repo=sys.argv[1]; path=sys.argv[2]; pat=sys.argv[3] if len(sys.argv)>3 else None
    lines=blob(path, repo=repo)
    print(f"# {repo}/{path} ({len(lines)} lines)")
    import re
    for n,l in enumerate(lines,1):
        if pat is None or re.search(pat,l,re.I):
            print(f"{n:5d}  {l}")
