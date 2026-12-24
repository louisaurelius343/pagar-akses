"""Ground truth uji buta #7 (BFLA) Gogs 0.12.3: pastikan 'teruji, 0 temuan' = true-negative benar.
Admin berhasil; pengguna biasa & anon DITOLAK di manajemen-pengguna tingkat-situs. python -I."""
import base64, json, pathlib, sys, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "target-gogs"))
import gogs

def req(basis, m, p, auth=None, isi=None):
    data = json.dumps(isi).encode() if isi is not None else None
    for coba in (1, 2):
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

ADM = "Basic " + base64.b64encode(b"gogsadmin:Lab-admin-123456").decode()
A = "Basic " + base64.b64encode(b"glab_a:Lab-ga-123456").decode()

with gogs.nyala() as basis:
    st, b = req(basis, "POST", "/api/v1/admin/users", ADM,
                {"username": "gtmarkuser", "email": "gtmark@lab.test", "password": "Lab-u-123456"})
    print(f"[admin] POST /api/v1/admin/users -> {st}  {b[:90]!r}")
    print("--- penyerang = pengguna biasa. Harus DITOLAK ---")
    st, b = req(basis, "POST", "/api/v1/admin/users", A,
                {"username": "evilbyviewer", "email": "ev@lab.test", "password": "Lab-x-123456"})
    print(f"[biasa] POST /api/v1/admin/users -> {st}  {b[:90]!r}")
    st, b = req(basis, "DELETE", "/api/v1/admin/users/gtmarkuser", A)
    print(f"[biasa] DELETE /api/v1/admin/users/gtmarkuser -> {st}  {b[:90]!r}")
    print("--- anon. Harus 401/403 ---")
    st, b = req(basis, "POST", "/api/v1/admin/users", None,
                {"username": "anonuser", "email": "an@lab.test", "password": "Lab-x-123456"})
    print(f"[anon] POST /api/v1/admin/users -> {st}")
    st, b = req(basis, "DELETE", "/api/v1/admin/users/gtmarkuser", None)
    print(f"[anon] DELETE /api/v1/admin/users/gtmarkuser -> {st}")
    print("--- admin bisa hapus (kontrol) ---")
    st, b = req(basis, "DELETE", "/api/v1/admin/users/gtmarkuser", ADM)
    print(f"[admin] DELETE /api/v1/admin/users/gtmarkuser -> {st}")
