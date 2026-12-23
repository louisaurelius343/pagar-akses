"""Meluncurkan File Browser v2.23.0 lokal untuk uji pagar-akses, lalu membersihkannya.

Dua pengguna NON-admin (pauser, pbuser), masing-masing scope sendiri berisi 'pagar.txt'.
Auth JSON: POST /api/login -> token JWT mentah (teks), dipakai di header X-Auth.
Semuanya di 127.0.0.1, data palsu, dihapus di akhir.
"""
import contextlib, json, os, shutil, subprocess, tempfile, time, urllib.request, urllib.error

EXE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin", "filebrowser.exe")
PORT = 33460
ADMIN = ("admin", "Lab-admin-123456")
PENGGUNA = [("pauser", "Lab-pa-123456", "/pa"), ("pbuser", "Lab-pb-123456", "/pb")]


def _fb(db, *args, cwd=None):
    r = subprocess.run([EXE, "-d", db, *args], capture_output=True, text=True, cwd=cwd, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"filebrowser {args[:2]}: {r.returncode}\n{r.stdout}\n{r.stderr}")
    return r


def _login(base, nama, sandi):
    data = json.dumps({"username": nama, "password": sandi, "recaptcha": ""}).encode()
    req = urllib.request.Request(base + "/api/login", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as x:
        return x.read().decode().strip()


@contextlib.contextmanager
def nyala():
    tmp = tempfile.mkdtemp(prefix="pagar-fb-")
    root = os.path.join(tmp, "root")
    db = os.path.join(tmp, "fb.db")
    proc = None
    try:
        for _, _, scope in PENGGUNA:
            d = os.path.join(root, scope.strip("/"))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, "pagar.txt"), "w") as f:
                f.write("berkas uji pagar-akses\n")
        _fb(db, "config", "init")
        _fb(db, "config", "set", "-a", "127.0.0.1", "-p", str(PORT), "-r", root, "--auth.method=json")
        _fb(db, "users", "add", ADMIN[0], ADMIN[1], "--perm.admin")
        for nama, sandi, scope in PENGGUNA:
            _fb(db, "users", "add", nama, sandi, "--perm.admin=false", "--scope=" + scope)
        proc = subprocess.Popen([EXE, "-d", db, "-a", "127.0.0.1", "-p", str(PORT), "-r", root],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{PORT}"
        for _ in range(60):
            try:
                _login(base, *ADMIN[:2])
                break
            except (urllib.error.URLError, ConnectionError, OSError):
                if proc.poll() is not None:
                    raise RuntimeError("filebrowser mati saat boot")
                time.sleep(0.5)
        else:
            raise RuntimeError("filebrowser tak siap")
        yield base
    finally:
        if proc and proc.poll() is None:
            proc.terminate()
            with contextlib.suppress(Exception):
                proc.wait(timeout=10)
        with contextlib.suppress(Exception):
            shutil.rmtree(tmp, ignore_errors=True)
