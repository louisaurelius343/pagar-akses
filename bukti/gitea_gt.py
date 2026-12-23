import sys,json,base64,secrets,urllib.request
sys.path.insert(0,"D:/labs/pagar-akses/target-gitea"); import gitea
def auth(u,p): return "Basic "+base64.b64encode(f"{u}:{p}".encode()).decode()
A=auth("pauser","Lab-pa-123456"); V=auth("pbuser","Lab-pb-123456")
def req(B,m,path,body=None,a=None):
    h={}; data=None
    if body is not None: data=json.dumps(body).encode(); h["Content-Type"]="application/json"
    if a: h["Authorization"]=a
    r=urllib.request.Request(B+path,data,h,method=m)
    try: x=urllib.request.urlopen(r,timeout=15); return x.status,x.read()
    except urllib.error.HTTPError as e: return e.code,e.read()
with gitea.nyala() as B:
    R="RAHASIA"+secrets.token_hex(6)
    st,b=req(B,"POST","/api/v1/user/repos",{"name":"gt","description":R,"private":True,"auto_init":False},V)
    print("B buat repo privat:",st, ("full_name" in b.decode()))
    st,b=req(B,"POST","/api/v1/repos/pbuser/gt/issues",{"title":R,"body":R},V)
    print("B buat isu:",st)
    tests={
      "A baca repo":        ("GET","/api/v1/repos/pbuser/gt"),
      "A list isu":         ("GET","/api/v1/repos/pbuser/gt/issues"),
      "A baca isu#1":       ("GET","/api/v1/repos/pbuser/gt/issues/1"),
      "A komentar isu":     ("GET","/api/v1/repos/pbuser/gt/issues/1/comments"),
      "A contents":         ("GET","/api/v1/repos/pbuser/gt/contents"),
      "A kolaborator":      ("GET","/api/v1/repos/pbuser/gt/collaborators"),
      "A branches":         ("GET","/api/v1/repos/pbuser/gt/branches"),
      "A activities/feeds": ("GET","/api/v1/repos/pbuser/gt/activities/feeds"),
      "A subscription":     ("GET","/api/v1/repos/pbuser/gt/subscription"),
      "A search repo":      ("GET","/api/v1/repos/search?q=gt&private=true"),
      "A languages":        ("GET","/api/v1/repos/pbuser/gt/languages"),
      "A times(waktu)":     ("GET","/api/v1/repos/pbuser/gt/times"),
    }
    for lab,(m,p) in tests.items():
        st,bb=req(B,m,p,None,A); print(f"  {lab:20} {st}  bocor={R.encode() in bb}")
    st,bb=req(B,"GET","/api/v1/repos/pbuser/gt",None,None); print(f"  {'anon baca repo':20} {st}  bocor={R.encode() in bb}")
    st,bb=req(B,"GET","/api/v1/repos/pbuser/gt",None,V); print(f"  {'(kontrol) B baca':20} {st}  bocor={R.encode() in bb}")
