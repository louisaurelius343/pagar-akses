"""Menyalakan Gitea 1.18.0 di 127.0.0.1 dengan data palsu, membuat 3 akun via CLI, lalu membersihkan.

Akun A & B (penyerang & korban) dibuat non-admin; satu admin buangan dibuat lebih dulu.
Kredensial A & B dibaca dari aturan/gitea.toml agar peluncur dan penguji sepakat.
"""
import contextlib, os, pathlib, shutil, subprocess, tempfile, time, tomllib, urllib.request

SINI = pathlib.Path(__file__).resolve().parent
EXE = SINI / "bin" / "gitea-1.18.0-windows-4.0-amd64.exe"
PORT = 33440

APP_INI = """APP_NAME = lab-pagar
RUN_MODE = prod
WORK_PATH = {dir}

[server]
PROTOCOL = http
HTTP_ADDR = 127.0.0.1
HTTP_PORT = {port}
ROOT_URL = http://127.0.0.1:{port}/
DISABLE_SSH = true
START_SSH_SERVER = false
LFS_START_SERVER = false
OFFLINE_MODE = true
APP_DATA_PATH = {dir}/data

[database]
DB_TYPE = sqlite3
PATH = {dir}/gitea.db
LOG_SQL = false

[repository]
ROOT = {dir}/repos

[security]
INSTALL_LOCK = true
SECRET_KEY = {secret_key}
INTERNAL_TOKEN = {internal_token}
PASSWORD_HASH_ALGO = pbkdf2
MIN_PASSWORD_LENGTH = 6

[oauth2]
JWT_SECRET = {jwt_secret}

[service]
DISABLE_REGISTRATION = true
REQUIRE_SIGNIN_VIEW = false
ENABLE_NOTIFY_MAIL = false

[mailer]
ENABLED = false

[indexer]
REPO_INDEXER_ENABLED = false

[actions]
ENABLED = false

[session]
PROVIDER = memory

[cache]
ADAPTER = memory

[log]
MODE = console
LEVEL = Warn
"""


def _secret(nama):
    return subprocess.run([str(EXE), "generate", "secret", nama],
                          capture_output=True, text=True, check=True).stdout.strip()


def _cli(ini, dirr, *args):
    env = {**os.environ, "GITEA_WORK_DIR": str(dirr)}
    r = subprocess.run([str(EXE), *args, "-c", str(ini)], capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError("gitea " + " ".join(args) + ":\n" + r.stdout + r.stderr)
    return r


@contextlib.contextmanager
def nyala():
    aturan = tomllib.load(open(SINI.parent / "aturan" / "gitea.toml", "rb"))
    pengguna = aturan["akun"]["pengguna"]
    data = pathlib.Path(tempfile.mkdtemp(prefix="gitea-"))
    ini = data / "app.ini"
    ini.write_text(APP_INI.format(dir=data.as_posix(), port=PORT,
                                  secret_key=_secret("SECRET_KEY"),
                                  internal_token=_secret("INTERNAL_TOKEN"),
                                  jwt_secret=_secret("JWT_SECRET")), encoding="utf-8")
    _cli(ini, data, "migrate")
    _cli(ini, data, "admin", "user", "create", "--username", "labadmin",
         "--password", "Lab-admin-123456", "--email", "labadmin@lab.test",
         "--admin", "--must-change-password=false")
    for u in pengguna:
        _cli(ini, data, "admin", "user", "create", "--username", u["username"],
             "--password", u["password"], "--email", u["username"] + "@lab.test",
             "--admin=false", "--must-change-password=false")

    log = open(data / "web.log", "wb")
    env = {**os.environ, "GITEA_WORK_DIR": str(data)}
    p = subprocess.Popen([str(EXE), "web", "-c", str(ini)], cwd=data,
                         stdout=log, stderr=subprocess.STDOUT, env=env)
    basis = f"http://127.0.0.1:{PORT}"
    try:
        batas = time.time() + 60
        while True:
            try:
                urllib.request.urlopen(basis + "/api/v1/version", timeout=2).read()
                break
            except OSError:
                if p.poll() is not None or time.time() > batas:
                    log.flush()
                    raise RuntimeError("gitea gagal menyala:\n" +
                                       (data / "web.log").read_text("utf-8", "replace")[-2000:])
                time.sleep(0.4)
        yield basis
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
        log.close()
        for _ in range(5):
            shutil.rmtree(data, ignore_errors=True)
            if not data.exists():
                break
            time.sleep(0.5)
