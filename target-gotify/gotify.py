"""Menyalakan Gotify v2.4.0 lokal (SQLite, data palsu), membuat 2 pengguna non-admin lewat
admin API, lalu mematikannya. Dipakai jalankan.py. Binary tak tepercaya: dijalankan dari
folder datanya sendiri, path diberikan sebagai argumen; tak ada interpreter dijalankan dari bin/."""
import base64, contextlib, json, os, pathlib, shutil, signal, subprocess, tempfile, time, urllib.request

SINI = pathlib.Path(__file__).resolve().parent
EXE = SINI / "bin" / "gotify-windows-amd64.exe"
PORT = 33450
BASIS = f"http://127.0.0.1:{PORT}"
# dibuat via admin; harus cocok dengan aturan/gotify.toml
PENGGUNA = [("pauser", "Lab-pa-123456"), ("pbuser", "Lab-pb-123456")]


def _req(metode, path, auth=None, isi=None):
    data = json.dumps(isi).encode() if isi is not None else None
    r = urllib.request.Request(BASIS + path, data=data, method=metode,
                               headers={"Content-Type": "application/json"} | ({"Authorization": auth} if auth else {}))
    try:
        with urllib.request.urlopen(r, timeout=10) as x:
            return x.status, x.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@contextlib.contextmanager
def nyala():
    data = pathlib.Path(tempfile.mkdtemp(prefix="gotify-lab-"))
    env = dict(os.environ,
               GOTIFY_SERVER_PORT=str(PORT),
               GOTIFY_DATABASE_DIALECT="sqlite3",
               GOTIFY_DATABASE_CONNECTION="gotify.db",
               GOTIFY_DEFAULTUSER_NAME="admin",
               GOTIFY_DEFAULTUSER_PASS="admin",
               GOTIFY_PASSSTRENGTH="4",
               GOTIFY_REGISTRATION="false")
    proc = subprocess.Popen([str(EXE)], cwd=str(data), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                if _req("GET", "/version")[0] == 200:
                    break
            except Exception:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("Gotify tak kunjung siap")
        admin = "Basic " + base64.b64encode(b"admin:admin").decode()
        for nama, sandi in PENGGUNA:
            st, b = _req("POST", "/user", admin, {"name": nama, "pass": sandi, "admin": False})
            if st not in (200, 201):
                raise RuntimeError(f"buat user {nama}: {st} {b[:120]!r}")
        yield BASIS
    finally:
        with contextlib.suppress(Exception):
            proc.terminate()
            proc.wait(timeout=10)
        for _ in range(10):
            try:
                shutil.rmtree(data); break
            except Exception:
                time.sleep(0.3)
