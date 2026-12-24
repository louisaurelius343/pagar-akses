"""Menyalakan Gogs 0.12.3 lokal (SQLite, data palsu), membuat 1 admin + 2 pengguna biasa lewat CLI
`gogs admin create-user`, lalu mematikannya. Dipakai jalankan.py. Binary tak tepercaya: dijalankan
dgn cwd folder binary (baca templates/public) tetapi SEMUA path data mutlak ke folder sementara;
--config diberi path mutlak. Tak ada interpreter dijalankan dari bin/."""
import contextlib, getpass, pathlib, shutil, secrets, subprocess, tempfile, time, urllib.request, urllib.error

SINI = pathlib.Path(__file__).resolve().parent
DIR = SINI / "bin" / "gogs"
EXE = DIR / "gogs.exe"
PORT = 33472
BASIS = f"http://127.0.0.1:{PORT}"
ADMIN = ("gogsadmin", "Lab-admin-123456")      # harus cocok dgn aturan/gogs.toml [akun].admin
PENGGUNA = [("glab_a", "Lab-ga-123456"), ("glab_b", "Lab-gb-123456")]

APPINI = """RUN_USER = {user}
RUN_MODE = prod

[database]
TYPE = sqlite3
PATH = {db}

[repository]
ROOT = {repos}

[server]
DOMAIN = 127.0.0.1
HTTP_ADDR = 127.0.0.1
HTTP_PORT = {port}
ROOT_URL = http://127.0.0.1:{port}/
DISABLE_SSH = true
OFFLINE_MODE = true
APP_DATA_PATH = {appdata}

[security]
INSTALL_LOCK = true
SECRET_KEY = {secret}

[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = false
ENABLE_CAPTCHA = false

[session]
PROVIDER = memory

[log]
MODE = console
LEVEL = Error
ROOT_PATH = {logp}
"""


def _get(path):
    try:
        with urllib.request.urlopen(BASIS + path, timeout=10) as x:
            return x.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return None


@contextlib.contextmanager
def nyala():
    data = pathlib.Path(tempfile.mkdtemp(prefix="gogs-lab-"))
    ini = data / "app.ini"
    ini.write_text(APPINI.format(
        user=getpass.getuser(), db=(data / "gogs.db").as_posix(),
        repos=(data / "repositories").as_posix(), port=PORT,
        appdata=(data / "appdata").as_posix(), secret=secrets.token_hex(16),
        logp=(data / "log").as_posix()), encoding="utf-8")
    cfg = ["--config", str(ini)]
    # web dulu: migrasi penuh tabel (CLI create-user 0.12.3 tak bikin tabel 'user' sendiri)
    proc = subprocess.Popen([str(EXE), "web", "--port", str(PORT)] + cfg, cwd=str(DIR),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(150):
            if _get("/api/v1/users/search?q=x") == 200:
                break
            time.sleep(0.2)
        else:
            raise RuntimeError("Gogs tak kunjung siap")
        # seed akun lewat CLI (web membaca DB langsung): 1 admin + 2 pengguna biasa
        for i, (nama, sandi) in enumerate([ADMIN] + PENGGUNA):
            arg = [str(EXE), "admin", "create-user", "--name", nama, "--password", sandi,
                   "--email", f"{nama}@lab.test"] + (["--admin"] if i == 0 else []) + cfg
            r = subprocess.run(arg, cwd=str(DIR), capture_output=True, text=True, timeout=60)
            if r.returncode != 0 and "already" not in (r.stdout + r.stderr).lower():
                raise RuntimeError(f"buat user {nama}: {r.returncode} {(r.stdout + r.stderr)[:200]}")
        yield BASIS
    finally:
        with contextlib.suppress(Exception):
            proc.terminate(); proc.wait(timeout=15)
        for _ in range(10):
            try:
                shutil.rmtree(data); break
            except Exception:
                time.sleep(0.3)
