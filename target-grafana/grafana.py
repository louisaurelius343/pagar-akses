"""Menyalakan Grafana OSS 8.5.0 lokal (SQLite, data palsu), membuat 2 pengguna biasa (peran Viewer,
BUKAN server-admin) lewat admin API, lalu mematikannya. Dipakai jalankan.py. Binary tak tepercaya:
dijalankan dengan --homepath sebagai argumen, cwd di folder data sementara; tak ada interpreter
dijalankan dari bin/. Admin bawaan = server-admin (akun ber-hak utk uji BFLA)."""
import base64, contextlib, json, os, pathlib, shutil, subprocess, tempfile, time, urllib.request, urllib.error

SINI = pathlib.Path(__file__).resolve().parent
HOME = SINI / "bin" / "grafana-8.5.0"
EXE = HOME / "bin" / "grafana-server.exe"
PORT = 33471
BASIS = f"http://127.0.0.1:{PORT}"
ADMIN = "Basic " + base64.b64encode(b"admin:Lab-admin-123456").decode()
# dibuat via admin; harus cocok dengan aturan/grafana.toml
PENGGUNA = [("glab_a", "Lab-ga-123456"), ("glab_b", "Lab-gb-123456")]


def _req(metode, path, auth=None, isi=None):
    data = json.dumps(isi).encode() if isi is not None else None
    r = urllib.request.Request(BASIS + path, data=data, method=metode,
                               headers={"Content-Type": "application/json"} | ({"Authorization": auth} if auth else {}))
    try:
        with urllib.request.urlopen(r, timeout=15) as x:
            return x.status, x.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@contextlib.contextmanager
def nyala():
    data = pathlib.Path(tempfile.mkdtemp(prefix="grafana-lab-"))
    env = dict(os.environ,
               GF_PATHS_DATA=str(data / "data"),
               GF_PATHS_LOGS=str(data / "logs"),
               GF_PATHS_PLUGINS=str(data / "plugins"),
               GF_PATHS_PROVISIONING=str(data / "provisioning"),
               GF_SERVER_HTTP_ADDR="127.0.0.1",
               GF_SERVER_HTTP_PORT=str(PORT),
               GF_SERVER_DOMAIN="127.0.0.1",
               GF_DATABASE_TYPE="sqlite3",
               GF_SECURITY_ADMIN_USER="admin",
               GF_SECURITY_ADMIN_PASSWORD="Lab-admin-123456",
               GF_USERS_ALLOW_SIGN_UP="false",
               GF_USERS_AUTO_ASSIGN_ORG="true",
               GF_USERS_AUTO_ASSIGN_ORG_ROLE="Viewer",
               GF_ANALYTICS_REPORTING_ENABLED="false",
               GF_ANALYTICS_CHECK_FOR_UPDATES="false",
               GF_LOG_MODE="console",
               GF_LOG_LEVEL="error")
    for sub in ("data", "logs", "plugins", "provisioning"):  # Grafana tak membuat folder path-nya sendiri
        (data / sub).mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen([str(EXE), f"--homepath={HOME}"], cwd=str(data), env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(300):
            try:
                st, b = _req("GET", "/api/health")
                if st == 200 and json.loads(b).get("database") == "ok":
                    break
            except Exception:
                pass
            time.sleep(0.2)
        else:
            raise RuntimeError("Grafana tak kunjung siap")
        # pengguna biasa: dibuat server-admin, lalu dipastikan Viewer di org 1 (bukan server-admin)
        for login, sandi in PENGGUNA:
            st, b = _req("POST", "/api/admin/users", ADMIN,
                         {"name": login, "email": f"{login}@lab.test", "login": login, "password": sandi})
            if st not in (200, 201):
                raise RuntimeError(f"buat user {login}: {st} {b[:160]!r}")
            st, b = _req("POST", "/api/orgs/1/users", ADMIN, {"loginOrEmail": login, "role": "Viewer"})
            if st not in (200, 201) and b"already" not in b.lower():
                raise RuntimeError(f"tambah org {login}: {st} {b[:160]!r}")
        yield BASIS
    finally:
        with contextlib.suppress(Exception):
            proc.terminate()
            proc.wait(timeout=15)
        for _ in range(10):
            try:
                shutil.rmtree(data); break
            except Exception:
                time.sleep(0.3)
