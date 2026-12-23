import json, pathlib, secrets, sys
ROOT = pathlib.Path(r"D:/labs/pagar-akses"); sys.path.insert(0, str(ROOT/"target")); sys.path.insert(0, str(ROOT))
import vikunja, pagar
def mk(k):
    n="o"+secrets.token_hex(4); s=secrets.token_urlsafe(18)
    k.kirim("POST","/register",None,{"username":n,"password":s,"email":n+"@e.test"})
    _,b=k.kirim("POST","/login",None,{"username":n,"password":s}); return "Bearer "+json.loads(b)["token"]
def J(r):
    try: return json.loads(r[1])
    except: return r[1]
with vikunja.nyala("2.1.0") as basis:
    k=pagar.Klien(basis+"/api/v1"); A=mk(k); B=mk(k)
    g=lambda au,p:k.kirim("GET",p,au); pu=lambda au,p,i:k.kirim("PUT",p,au,i); po=lambda au,p,i:k.kirim("POST",p,au,i); de=lambda au,p:k.kirim("DELETE",p,au)
    # A & B masing-masing proyek+view+task; B juga share
    pA=J(pu(A,"/projects",{"title":"pA"}))["id"]; vA=J(pu(A,f"/projects/{pA}/views",{"title":"vA","view_kind":"list","bucket_configuration_mode":"manual"}))["id"]
    pB=J(pu(B,"/projects",{"title":"pB"}))["id"]; vB=J(pu(B,f"/projects/{pB}/views",{"title":"vB","view_kind":"list","bucket_configuration_mode":"manual"}))["id"]
    tB=J(pu(B,f"/projects/{pB}/tasks",{"title":"tB"}))["id"]
    shA=J(pu(A,f"/projects/{pA}/shares",{"right":0})); shB=J(pu(B,f"/projects/{pB}/shares",{"right":0}))
    print("share id A=%s B=%s (global unik?)"%(shA.get("id"),shB.get("id")))
    print("\n[1] A DELETE /projects/{pA}/views/{vB}  (proyek A, view B):", de(A,f"/projects/{pA}/views/{vB}")[0])
    print("    view B (%s) masih ada di daftar B?"%vB, vB in [v.get('id') for v in J(g(B,f"/projects/{pB}/views")) if isinstance(v,dict)])
    print("\n[2] A DELETE /projects/{pA}/shares/{shB}  (proyek A, share-id B=%s):"%shB.get("id"), de(A,f"/projects/{pA}/shares/{shB.get('id')}")[0])
    print("    share B (%s) masih ada di daftar B?"%shB.get("id"), shB.get("id") in [x.get('id') for x in J(g(B,f"/projects/{pB}/shares")) if isinstance(x,dict)])
    print("\n[3] A POST /tasks/{tB}/position  body view=vA  (task B, view A):", po(A,f"/tasks/{tB}/position",{"position":777,"project_view_id":vA})[0])
    # efek? posisi per (task,view). task B di view A tak bermakna; cek apakah error atau no-op
