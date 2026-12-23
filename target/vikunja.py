"""Menyalakan satu versi Vikunja di 127.0.0.1 dengan database kosong, lalu membersihkannya."""
import contextlib, os, pathlib, secrets, shutil, subprocess, tempfile, time, urllib.request

SINI = pathlib.Path(__file__).resolve().parent
PORT = {"2.1.0": 34561, "2.3.0": 34563}


@contextlib.contextmanager
def nyala(versi):
    exe = next((SINI / f"v{versi}").glob("vikunja-*.exe"))
    data = pathlib.Path(tempfile.mkdtemp(prefix=f"vikunja-{versi}-"))
    port = PORT[versi]
    rahasia = secrets.token_hex(32)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("VIKUNJA_")}
    env.update({
        "VIKUNJA_SERVICE_INTERFACE": f"127.0.0.1:{port}",
        "VIKUNJA_SERVICE_PUBLICURL": f"http://127.0.0.1:{port}/",
        "VIKUNJA_SERVICE_ROOTPATH": str(data),
        "VIKUNJA_SERVICE_JWTSECRET": rahasia,
        "VIKUNJA_SERVICE_SECRET": rahasia,
        "VIKUNJA_DATABASE_TYPE": "sqlite",
        "VIKUNJA_DATABASE_PATH": str(data / "vikunja.db"),
        "VIKUNJA_FILES_BASEPATH": "files",
        "VIKUNJA_MAILER_ENABLED": "false",
        "VIKUNJA_RATELIMIT_ENABLED": "false",
        "VIKUNJA_LOG_PATH": str(data / "logs"),
    })
    log = open(data / "keluaran.log", "wb")
    p = subprocess.Popen([str(exe), "web"], cwd=data, env=env, stdout=log, stderr=subprocess.STDOUT)
    basis = f"http://127.0.0.1:{port}"
    try:
        batas = time.time() + 40
        while True:
            try:
                urllib.request.urlopen(basis + "/api/v1/info", timeout=2).read()
                break
            except OSError:
                if p.poll() is not None or time.time() > batas:
                    log.flush()
                    raise RuntimeError("Vikunja gagal menyala:\n" + (data / "keluaran.log").read_text("utf-8", "replace")[-2000:])
                time.sleep(0.2)
        yield basis
    finally:
        p.terminate()
        p.wait(10)
        log.close()
        shutil.rmtree(data, ignore_errors=True)
