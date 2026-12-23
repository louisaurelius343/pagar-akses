import json, pathlib, secrets, sys
ROOT = pathlib.Path(r"D:/labs/pagar-akses")
sys.path.insert(0, str(ROOT / "target")); sys.path.insert(0, str(ROOT))
import vikunja, pagar

def mk(k):
    nama="o"+secrets.token_hex(4); sandi=secrets.token_urlsafe(18)
    k.kirim("POST","/register",None,{"username":nama,"password":sandi,"email":nama+"@e.test"})
    _,b=k.kirim("POST","/login",None,{"username":nama,"password":sandi})
    return "Bearer "+json.loads(b)["token"]

with vikunja.nyala("2.1.0") as basis:
    k=pagar.Klien(basis+"/api/v1")
    A=mk(k); B=mk(k)
    def put(auth,p,isi): return k.kirim("PUT",p,auth,isi)
    def post(auth,p,isi): return k.kirim("POST",p,auth,isi)
    def get(auth,p): return k.kirim("GET",p,auth)
    # B membuat proyek privat + task + view + bucket, bertanda rahasia
    TB="RAHASIA_"+secrets.token_hex(3)
    pB=json.loads(put(B,"/projects",{"title":"pB","description":TB})[1])["id"]
    tB=json.loads(put(B,f"/projects/{pB}/tasks",{"title":TB,"description":TB})[1])["id"]
    vB=json.loads(put(B,f"/projects/{pB}/views",{"title":"vB","view_kind":"kanban","bucket_configuration_mode":"manual"})[1])["id"]
    # A membuat miliknya sendiri
    pA=json.loads(put(A,"/projects",{"title":"pA","description":"A"})[1])["id"]
    vA=json.loads(put(A,f"/projects/{pA}/views",{"title":"vA","view_kind":"kanban","bucket_configuration_mode":"manual"})[1])["id"]
    bA=json.loads(put(A,f"/projects/{pA}/views/{vA}/buckets",{"title":"bA"})[1])["id"]
    print("B task id",tB,"marker",TB)
    print("\n(c) A tambah task B ke bucket A sendiri (body task_id=B):")
    st,b=post(A,f"/projects/{pA}/views/{vA}/buckets/{bA}/tasks",{"task_id":tB,"bucket_id":bA,"project_view_id":vA})
    print("   ->",st,str(b)[:200])
    print("   bocor marker B?", TB in str(b))
    print("\n   bisakah A baca task B langsung? GET /tasks/"+str(tB)+":")
    st,b=get(A,f"/tasks/{tB}"); print("   ->",st,"marker?",TB in str(b))
    print("\n(b) A ubah bucket di VIEW milik B (path view=vB): POST /projects/{pA}/views/{vB}/buckets/{bA}:")
    st,b=post(A,f"/projects/{pA}/views/{vB}/buckets/{bA}",{"title":"DIUBAH_A"})
    print("   ->",st,str(b)[:160])
    # apakah view B benar-benar berubah menurut B?
    st,b=get(B,f"/projects/{pB}/views/{vB}/buckets"); print("   B lihat buckets view-nya:",st,str(b)[:200])
