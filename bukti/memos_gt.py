import sys,json,secrets,urllib.request
sys.path.insert(0,"D:/labs/pagar-akses/target-memos"); import memos
def mk():
    def req(m,path,body=None,tok=None):
        h={};data=None
        if body is not None: data=json.dumps(body).encode(); h["Content-Type"]="application/json"
        if tok: h["Authorization"]="Bearer "+tok
        r=urllib.request.Request(B+path,data,h,method=m)
        try: resp=urllib.request.urlopen(r,timeout=15); return resp.status,resp.read()
        except urllib.error.HTTPError as e: return e.code,e.read()
    return req
with memos.nyala() as B:
    req=mk()
    def user(u):
        req("POST","/api/users",{"username":u,"password":"sandi-panjang-123"})
        _,b=req("POST","/api/auth/signin",{"passwordCredentials":{"username":u,"password":"sandi-panjang-123"}})
        return json.loads(b)["accessToken"]
    adm=user("adm"+secrets.token_hex(3))   # admin buangan (pertama)
    A=user("aa"+secrets.token_hex(3))       # USER
    V=user("vv"+secrets.token_hex(3))       # USER (korban)
    R="RAHASIA"+secrets.token_hex(6)
    _,b=req("POST","/api/memos",{"content":R,"visibility":"PRIVATE"},tok=V)
    nm=json.loads(b)["name"]; uid=nm.split("/")[-1]
    print("memo PRIVATE korban:",nm)
    print("peran A: cek siapa admin -> A role lewat buat memo publik hanya utk pastikan A bukan admin")
    for label,(m,path,tok) in {
        "A baca memo V":      ("GET",   f"/api/memos/{uid}", A),
        "A ubah memo V":      ("PATCH", f"/api/memos/{uid}", A),
        "A hapus memo V":     ("DELETE",f"/api/memos/{uid}", A),
        "A baca reaksi V":    ("GET",   f"/api/memos/{uid}/reactions", A),
        "A baca relasi V":    ("GET",   f"/api/memos/{uid}/relations", A),
        "A baca lampiran V":  ("GET",   f"/api/memos/{uid}/attachments", A),
        "A lihat share V":    ("GET",   f"/api/memos/{uid}/shares", A),
        "anon baca memo V":   ("GET",   f"/api/memos/{uid}", None),
        "A list (bocor priv?)":("GET",  f"/api/memos", A),
    }.items():
        body={"content":"ubah"} if m=="PATCH" else None
        st,bb=req(m,path,body,tok=tok)
        print(f"  {label:22} {m:6} -> {st}  bocor={R.encode() in bb}")
    # kontrol: V bisa baca sendiri
    st,bb=req("GET",f"/api/memos/{uid}",tok=V); print(f"  (kontrol) V baca sendiri -> {st} bocor={R.encode() in bb}")
