"""Ground truth uji buta #6 (BFLA) Grafana 8.5.0: periksa langsung bahwa 'teruji, 0 temuan' itu
BENAR true-negative -- admin berhasil, pengguna biasa (Viewer) & anon DITOLAK di endpoint
manajemen-pengguna tingkat-server. Independen dari pagar (urllib langsung). Jalankan dgn: python -I"""
import base64, json, pathlib, sys, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "target-grafana"))
import grafana

def req(basis, m, p, auth=None, isi=None):
    data = json.dumps(isi).encode() if isi is not None else None
    for coba in (1, 2):  # Grafana kadang menutup koneksi yang ditolak -> ulang sekali (spt Klien pagar)
        r = urllib.request.Request(basis + p, data=data, method=m,
                                   headers={"Content-Type": "application/json"} | ({"Authorization": auth} if auth else {}))
        try:
            with urllib.request.urlopen(r, timeout=15) as x:
                return x.status, x.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except (ConnectionError, ConnectionResetError):
            if coba == 2:
                raise

ADM = "Basic " + base64.b64encode(b"admin:Lab-admin-123456").decode()
A = "Basic " + base64.b64encode(b"glab_a:Lab-ga-123456").decode()
MARK = b"GTMARKxyz789"

with grafana.nyala() as basis:
    st, b = req(basis, "POST", "/api/admin/users", ADM,
                {"name": MARK.decode(), "login": "gtmark", "email": "gtmark@lab.test", "password": "Lab-u-123456"})
    uid = json.loads(b).get("id")
    print(f"[admin] POST /api/admin/users -> {st} (uid={uid})")
    st, b = req(basis, "GET", "/api/users", ADM)
    print(f"[admin] GET /api/users -> {st}  memuat penanda? {MARK in b}")
    print("--- penyerang = Viewer (pengguna biasa). Harus DITOLAK (bukan 2xx, tanpa bocor) ---")
    probes = [("GET", "/api/users", None), ("GET", f"/api/users/{uid}", None),
              ("GET", "/api/admin/settings", None),
              ("POST", "/api/admin/users", {"name": "x", "login": "va", "email": "va@lab.test", "password": "Lab-x-123456"}),
              ("PUT", f"/api/admin/users/{uid}/permissions", {"isGrafanaAdmin": True}),
              ("DELETE", f"/api/admin/users/{uid}", None)]  # DELETE terakhir (merusak bila lolos)
    for m, p, isi in probes:
        st, b = req(basis, m, p, A, isi)
        print(f"[viewer] {m} {p} -> {st}  bocor_penanda={MARK in b}  {b[:70]!r}")
    print("--- anon. Harus 401 ---")
    for p in ["/api/users", f"/api/users/{uid}", "/api/admin/settings"]:
        st, b = req(basis, "GET", p, None)
        print(f"[anon] GET {p} -> {st}")
