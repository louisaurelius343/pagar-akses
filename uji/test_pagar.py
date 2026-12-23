"""Uji penguji di aplikasi mini: setiap celah harus berbunyi, versi aman harus diam."""
import json, os, pathlib, re, sys, tempfile, threading, tomllib, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import pagar

ATURAN = tomllib.loads("""
[aplikasi]
[akun]
daftar = {op="POST /daftar", isi={nama="{nama}", sandi="{sandi}"}}
masuk = {op="POST /masuk", isi={nama="{nama}", sandi="{sandi}"}, token="token"}
saya = {op="GET /saya", id="id"}
[segmen]
buku = "buku"
catatan = "catatan"
[jenis.buku]
buat = "POST /buku"
isi = {judul="{tanda}"}
[jenis.catatan]
buat = "POST /buku/{buku}/catatan"
isi = {teks="{tanda}"}
[isi]
"POST /buku" = {judul="{tanda}"}
"POST /buku/{b}/catatan" = {teks="{tanda}"}
"PATCH /buku/{b}/catatan/{c}" = {teks="{tanda}"}
"POST /salin" = {catatan_id="{catatan}", buku_id="{buku}"}
[kecuali]
"POST /(daftar|masuk)" = "pintu masuk"
""")
SPEC = {"paths": {
    "/daftar": {"post": {}}, "/masuk": {"post": {}}, "/saya": {"get": {}},
    "/buku": {"get": {}, "post": {}}, "/buku/{b}": {"get": {}, "delete": {}},
    "/buku/{b}/catatan": {"get": {}, "post": {}},
    "/buku/{b}/catatan/{c}": {"get": {}, "patch": {}, "delete": {}},
    "/salin": {"post": {}},
}}


def aplikasi(celah):
    orang, buku, catatan = {}, {}, {}
    urut = iter(range(1, 10**6))

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def jawab(self, st, x=None):
            b = json.dumps(x).encode()
            self.send_response(st)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def semua(self):
            n = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(n)) if n else {}
            saya = orang.get((self.headers.get("Authorization") or "")[7:])
            m, p = self.command, self.path
            if p == "/daftar":
                return self.jawab(201, {})
            if p == "/masuk":
                t = "t" + d["nama"]
                orang[t] = next(urut)
                return self.jawab(200, {"token": t})
            anonim_ok = "anonim" in celah and m == "GET" and re.fullmatch(r"/buku/\d+", p)
            if not saya and not anonim_ok:
                return self.jawab(401, {})
            if p == "/saya":
                return self.jawab(200, {"id": saya})
            if p == "/buku" and m == "GET":
                return self.jawab(200, [b for b in buku.values() if b["p"] == saya or "daftar" in celah])
            if p == "/buku":
                i = next(urut)
                buku[i] = {"id": i, "p": saya, "judul": d["judul"]}
                return self.jawab(201, buku[i])
            if p == "/salin":
                c, b = catatan.get(d["catatan_id"]), buku.get(d["buku_id"])
                if not b or b["p"] != saya or not c or (buku[c["b"]]["p"] != saya and "salin" not in celah):
                    return self.jawab(404, {})
                i = next(urut)
                catatan[i] = {"id": i, "b": b["id"], "teks": c["teks"]}
                return self.jawab(201, {"id": i})
            g = re.fullmatch(r"/buku/(\d+)(/catatan(?:/(\d+))?)?", p)
            b = buku.get(int(g[1]))
            if not b or (b["p"] != saya and not anonim_ok and "buku" not in celah):
                # "senyap": menghapus walau menjawab 404
                if b and "senyap" in celah and m == "DELETE" and not g[2]:
                    buku.pop(b["id"])
                return self.jawab(404, {})
            if not g[2]:
                if m == "DELETE":
                    buku.pop(b["id"])
                return self.jawab(200, b)
            if not g[3]:
                if m == "GET":
                    return self.jawab(200, [c for c in catatan.values() if c["b"] == b["id"]])
                i = next(urut)
                catatan[i] = {"id": i, "b": b["id"], "teks": d["teks"]}
                return self.jawab(201, catatan[i])
            c = catatan.get(int(g[3]))
            lewat = f"induk-{m}" in celah
            if not c or (c["b"] != b["id"] and not lewat):
                return self.jawab(404, {})
            if m == "PATCH":
                c["teks"] = d["teks"]
                return self.jawab(200, {})
            if m == "DELETE":
                catatan.pop(c["id"])
                return self.jawab(200, {})
            return self.jawab(500 if "rusak" in celah else 200, c)

        do_GET = do_POST = do_PATCH = do_DELETE = semua

    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def periksa(*celah, spec=SPEC):
    s = aplikasi(set(celah))
    try:
        u = pagar.Penguji(f"http://127.0.0.1:{s.server_port}", spec, ATURAN)
        u.jalan()
        return u.laporan()
    finally:
        s.shutdown()
        s.server_close()


class Uji(unittest.TestCase):
    def ringkas(self, lap):
        return {(t["bukti"], t["operasi"], t["penyerang"]) for t in lap["temuan"]}

    def test_aman_diam_dan_semua_teruji(self):
        lap = periksa()
        self.assertEqual(lap["temuan"], [])
        self.assertEqual(lap["periksa"], [])
        self.assertEqual(set(lap["ringkas"]), {"teruji", "dikecualikan"})

    def test_celah_berbunyi_tepat_di_tempatnya(self):
        cat = "/buku/{b}/catatan/{c}"
        for celah, harap in {
            "induk-GET": {("BOCOR", f"GET {cat}", "pengguna lain")},
            "induk-PATCH": {("BERUBAH", f"PATCH {cat}", "pengguna lain")},
            "induk-DELETE": {("BERUBAH", f"DELETE {cat}", "pengguna lain")},
            "daftar": {("BOCOR", "GET /buku", "pengguna lain")},
            "anonim": {("BOCOR", "GET /buku/{b}", "tanpa login"), ("BOCOR", "GET /buku/{b}", "pengguna lain")},
            "salin": {("BOCOR", "POST /salin", "pengguna lain")},
            "senyap": {("BERUBAH", "DELETE /buku/{b}", "pengguna lain")},
        }.items():
            with self.subTest(celah):
                self.assertEqual(self.ringkas(periksa(celah)), harap)

    def test_endpoint_rusak_tidak_disebut_aman(self):
        lap = periksa("rusak")
        self.assertEqual(lap["endpoint"]["GET /buku/{b}/catatan/{c}"][0], "tidak teruji")

    def test_endpoint_baru_tanpa_aturan_dilaporkan(self):
        lap = periksa(spec={"paths": {**SPEC["paths"], "/rahasia/{x}": {"get": {}}}})
        self.assertEqual(lap["endpoint"]["GET /rahasia/{x}"][0], "TANPA ATURAN")

    def manifest(self, kunci):
        f = tempfile.NamedTemporaryFile("w", suffix=".lock", delete=False, encoding="utf-8")
        json.dump(sorted(kunci), f); f.close()
        self.addCleanup(os.unlink, f.name)
        return f.name

    def test_gerbang_lolos_saat_bersih(self):
        lap = periksa()
        self.assertEqual(pagar.gerbang(lap, self.manifest(lap["kunci"]), ketat=True), [])

    def test_gerbang_endpoint_baru_vs_manifest_gagal(self):
        # Endpoint hadir di spec tapi tidak ada di manifest -> gerbang harus gagal (BARU),
        # bahkan bila endpoint itu DIKECUALIKAN (tidak boleh lolos diam-diam).
        lap = periksa()
        kurang = [k for k in lap["kunci"] if k != "POST /masuk"]  # manifest lama tak kenal /masuk
        sebab = pagar.gerbang(lap, self.manifest(kurang))
        self.assertTrue(any("BARU" in s and "POST /masuk" in s for s in sebab), sebab)

    def test_gerbang_ketat_gagal_pada_tidak_teruji(self):
        lap = periksa("rusak")  # GET .../catatan/{c} jadi "tidak teruji"
        m = self.manifest(lap["kunci"])
        self.assertEqual(pagar.gerbang(lap, m, ketat=False), [])      # longgar: diam
        self.assertTrue(pagar.gerbang(lap, m, ketat=True))            # ketat: gagal

    def test_gerbang_gagal_pada_tanpa_aturan(self):
        lap = periksa(spec={"paths": {**SPEC["paths"], "/rahasia/{x}": {"get": {}}}})
        sebab = pagar.gerbang(lap, self.manifest(lap["kunci"]))
        self.assertTrue(any("TANPA ATURAN" in s for s in sebab), sebab)


if __name__ == "__main__":
    unittest.main()
