"""Menyalakan memos di 127.0.0.1 dengan data kosong, lalu membersihkannya."""
import contextlib, os, pathlib, shutil, subprocess, tempfile, time, urllib.request

SINI = pathlib.Path(__file__).resolve().parent
PORT = 34571


@contextlib.contextmanager
def nyala():
    exe = SINI / "bin" / "memos.exe"
    data = pathlib.Path(tempfile.mkdtemp(prefix="memos-"))
    log = open(data / "keluaran.log", "wb")
    p = subprocess.Popen([str(exe), "--addr", "127.0.0.1", "--port", str(PORT),
                          "--data", str(data), "--driver", "sqlite", "--rate-limit=false"],
                         cwd=data, stdout=log, stderr=subprocess.STDOUT)
    basis = f"http://127.0.0.1:{PORT}"
    try:
        batas = time.time() + 40
        while True:
            try:
                urllib.request.urlopen(basis + "/healthz", timeout=2).read()
                break
            except OSError:
                if p.poll() is not None or time.time() > batas:
                    log.flush()
                    raise RuntimeError("memos gagal menyala:\n" + (data / "keluaran.log").read_text("utf-8", "replace")[-2000:])
                time.sleep(0.3)
        yield basis
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
        log.close()
        shutil.rmtree(data, ignore_errors=True)
