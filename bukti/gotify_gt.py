import base64, json, pathlib, sys, time, urllib.request as U, urllib.error
sys.path.insert(0, str(pathlib.Path("target-gotify").resolve()))
import gotify
def call(b,m,p,auth=None,isi=None,hdr=None):
    h={"Content-Type":"application/json"}
    if auth:h["Authorization"]=auth
    if hdr:h.update(hdr)
    for _ in range(3):
        r=U.Request(b+p,data=(json.dumps(isi).encode() if isi is not None else None),method=m,headers=h)
        try:
            with U.urlopen(r,timeout=10) as x:return x.status,x.read().decode("utf-8","replace")
        except urllib.error.HTTPError as e:return e.code,e.read().decode("utf-8","replace")
        except Exception as e:
            time.sleep(0.4); last=str(e)
    return "ERR",last
with gotify.nyala() as b:
    A="Basic "+base64.b64encode(b"pauser:Lab-pa-123456").decode()
    B="Basic "+base64.b64encode(b"pbuser:Lab-pb-123456").decode()
    appB=json.loads(call(b,"POST","/application",B,{"name":"appB","description":"SECRET_APP"})[1])
    cliB=json.loads(call(b,"POST","/client",B,{"name":"SECRET_CLIENT"})[1])
    call(b,"POST","/message",hdr={"X-Gotify-Key":appB["token"]},isi={"title":"SECRET_MSG","message":"rahasia-B","priority":5})
    mr=call(b,"GET","/message",B); msgs=json.loads(mr[1]); midB=msgs["messages"][0]["id"]
    print("setup: appB=%s cliB=%s msgB=%s"%(appB["id"],cliB["id"],midB))
    print("\n--- IDOR lintas-akun (A -> objek B); harap 40x ---")
    for lbl,m,p,i in [("PUT app B","PUT",f"/application/{appB['id']}",{"name":"HACK","description":"HACK"}),
                      ("DEL app B","DELETE",f"/application/{appB['id']}",None),
                      ("GET app B msgs","GET",f"/application/{appB['id']}/message",None),
                      ("DEL app B msgs","DELETE",f"/application/{appB['id']}/message",None),
                      ("PUT client B","PUT",f"/client/{cliB['id']}",{"name":"HACK"}),
                      ("DEL client B","DELETE",f"/client/{cliB['id']}",None),
                      ("DEL msg B","DELETE",f"/message/{midB}",None)]:
        st,bd=call(b,m,p,A,i); print(f"  A {lbl:16}: {st}  {('bocorB!' if ('SECRET' in bd or 'rahasia-B' in bd) else '')}{bd[:70] if st not in (200,201) else ''}")
    r=call(b,"GET","/message",A); print("  A GET /message bocor B?:", ("SECRET_MSG" in r[1] or "rahasia-B" in r[1]))
    print("\n--- eskalasi hak: A (non-admin) -> admin; harap 40x ---")
    for lbl,m,p,i in [("GET /user","GET","/user",None),("GET /user/1","GET","/user/1",None),
                      ("POST /user adm","POST","/user",{"name":"evil","pass":"evilpass123","admin":True}),
                      ("DEL /user/1","DELETE","/user/1",None)]:
        st,bd=call(b,m,p,A,i); print(f"  A {lbl:14}: {st}  {bd[:70] if st not in (200,201) else 'SUKSES!'}")
    print("\n--- kontrol: B utuh? ---")
    print("  B apps:", [x['description'] for x in json.loads(call(b,"GET","/application",B)[1])])
    print("  B clients:", [x['name'] for x in json.loads(call(b,"GET","/client",B)[1])])
