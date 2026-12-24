"""pagar-akses: menguji "bolehkah orang X melakukan aksi Y pada data Z?" untuk semua endpoint.

Kode ini tidak mengenal aplikasi tertentu. Yang khusus aplikasi ada di berkas aturan (TOML).

Cara menilai, tanpa AI dan tanpa menebak dari kode status:
- Setiap data korban memuat tanda acak. Tanda itu muncul di jawaban untuk penyerang = BOCOR.
- Data korban dipotret (oleh korban) sebelum dan sesudah serangan. Potret berubah = BERUBAH.
- Jawaban 2xx tanpa bukti di atas = PERIKSA (dilaporkan terpisah, bukan temuan).
- Pemilik harus berhasil melakukan aksi yang sama. Bila tidak, endpoint itu TIDAK TERUJI, bukan aman.
"""
import argparse, base64, collections, http.client, itertools, json, re, secrets, sys, time, tomllib, urllib.parse

METODE = {"get", "put", "post", "patch", "delete"}
PENYERANG, KORBAN, ADMIN = "A", "B", "P"  # penyerang, korban (sesama pengguna), admin (ber-hak, utk BFLA)


class Klien:
    """Satu koneksi HTTP yang dipakai ulang."""

    def __init__(self, basis, kepala_auth="Authorization"):
        u = urllib.parse.urlsplit(basis)
        self.host, self.port, self.awalan = u.hostname, u.port, u.path.rstrip("/")
        self.kepala_auth = kepala_auth  # nama header bawa-token; sebagian app pakai X-Auth, bukan Authorization
        self.kon, self.jumlah = None, 0

    def kirim(self, metode, path, auth=None, isi=None, berkas=None):
        kepala, data = {}, None
        if auth:
            kepala[self.kepala_auth] = auth
        if berkas:
            batas = "batas" + secrets.token_hex(8)
            nama, konten = berkas
            data = (f'--{batas}\r\nContent-Disposition: form-data; name="{nama}"; filename="uji.txt"\r\n'
                    f"Content-Type: text/plain\r\n\r\n{konten}\r\n--{batas}--\r\n").encode()
            kepala["Content-Type"] = "multipart/form-data; boundary=" + batas
        elif isi is not None:
            data = json.dumps(isi).encode()
            kepala["Content-Type"] = "application/json"
        self.jumlah += 1
        for coba in (1, 2):
            baru = self.kon is None
            if baru:
                self.kon = http.client.HTTPConnection(self.host, self.port, timeout=15)
            try:
                self.kon.request(metode, self.awalan + path, data, kepala)
                r = self.kon.getresponse()
                return r.status, r.read()
            except (http.client.RemoteDisconnected, ConnectionError):
                # Koneksi lama yang ditutup server boleh diulang sekali; koneksi baru tidak.
                self.kon.close()
                self.kon = None
                if baru or coba == 2:
                    raise


def ambil(data, jalur):
    for k in jalur.split("."):
        data = data[int(k)] if isinstance(data, list) else data[k]
    return data


def json_atau_teks(b):
    try:
        return json.loads(b)
    except ValueError:
        return b.decode("utf-8", "replace")


class GagalSiap(Exception):
    pass


class Operasi:
    """Satu endpoint. `slot` = tempat id data dipasang, di path maupun di body."""

    def __init__(self, metode, path, aturan, variasi=None):
        self.metode, self.path = metode, path
        self.kunci = f"{metode} {path}"
        self.variasi = variasi or {}
        self.nama = self.kunci + ("" if not variasi else " " + ",".join(f"{k}={v}" for k, v in variasi.items()))
        self.tanpa_aturan = []
        khusus = {**aturan.get("param", {}).get(self.kunci, {}), **self.variasi}
        self.bagian, self.slot = [], []
        sebelum = None
        for seg in path.strip("/").split("/"):
            m = re.fullmatch(r"\{(.+)\}", seg)
            if not m:
                self.bagian.append(("tetap", seg))
                sebelum = seg
                continue
            jenis = khusus.get(m[1]) or aturan.get("segmen", {}).get(sebelum)
            if jenis is None:
                self.tanpa_aturan.append(m[1])
            elif jenis.startswith("="):
                self.bagian.append(("tetap", jenis[1:]))
            else:
                self.bagian.append(("slot", len(self.slot)))
                self.slot.append(jenis)
        self.isi = aturan.get("isi", {}).get(self.kunci)
        self.slot_isi = []
        if self.isi is not None:
            self._cari_slot(self.isi, aturan)

    def _cari_slot(self, x, aturan):
        if isinstance(x, dict):
            for v in x.values():
                self._cari_slot(v, aturan)
        elif isinstance(x, list):
            for v in x:
                self._cari_slot(v, aturan)
        elif isinstance(x, str):
            m = re.fullmatch(r"\{([a-z_]+(?::\d+)?)\}", x)
            if m and m[1].split(":")[0] in aturan["jenis"]:
                self.slot_isi.append(m[1])


class Dunia:
    """Satu set data milik satu orang, dibuat seperlunya, dengan tanda acak sendiri."""

    def __init__(self, uji, orang):
        self.uji, self.orang = uji, orang
        self.tanda = f"KNR{orang}{secrets.token_hex(8)}"
        self.acak = "r" + secrets.token_hex(6)  # nilai unik per-dunia untuk nama yang wajib unik (bukan penanda bocor)
        self.id = {}

    def objek(self, acuan):
        if acuan in self.id:
            return self.id[acuan]
        nama = acuan.split(":")[0]
        j = self.uji.aturan["jenis"][nama]
        if "nilai" in j:  # data umum, misalnya nama pengguna
            self.id[acuan] = self.uji.akun[self.orang][j["nilai"]]
            return self.id[acuan]
        status, badan = self.jalankan(j["buat"], j.get("isi"))
        if not 200 <= status < 300:
            raise GagalSiap(f"membuat {nama}: {status} {badan[:160]!r}")
        if "id_op" in j:  # jawaban buat tak memuat id (mis. unggah berkas) -> ambil dari daftar
            for coba in range(6):  # daftar bisa kosong sesaat (commit SQLite tertinggal)
                status, badan = self.jalankan(j["id_op"], None)
                try:
                    self.id[acuan] = ambil(json.loads(badan), j.get("id", "id"))
                    break
                except (IndexError, KeyError, TypeError):
                    if coba == 5:
                        raise GagalSiap(f"id {nama}: daftar tak berisi id: {badan[:160]!r}")
                    time.sleep(0.2)
        else:
            self.id[acuan] = ambil(json.loads(badan), j.get("id", "id"))
        if j.get("id_akhir"):  # nama-sumber "memos/abc" -> "abc" (gaya AIP)
            self.id[acuan] = str(self.id[acuan]).split("/")[-1]
        for langkah in j.get("sesudah", []):
            self.wajib(langkah)
        return self.id[acuan]

    def wajib(self, langkah):
        status, badan = self.jalankan(langkah["op"], langkah.get("isi"))
        if not 200 <= status < 300:
            raise GagalSiap(f"{langkah['op']}: {status} {badan[:160]!r}")

    def jalankan(self, op, isi):
        # Hanya dipakai untuk menyiapkan data (bukan serangan), jadi 5xx sesekali boleh diulang.
        metode, path = op.split(" ", 1)
        path = re.sub(r"\{([a-z_]+(?::\d+)?)\}", lambda m: str(self.objek(m[1])), path)
        badan = self.isi(isi, lambda a: self.objek(a))
        for coba in range(3):
            st, b = self.uji.kirim(metode, path, self.orang, badan)
            if st < 500 or coba == 2:
                return st, b
            time.sleep(0.3 * (coba + 1))

    def isi(self, x, cari):
        """Mengisi {tanda}, {lawan}, dan acuan data di dalam body."""
        if isinstance(x, dict):
            return {k: self.isi(v, cari) for k, v in x.items()}
        if isinstance(x, list):
            return [self.isi(v, cari) for v in x]
        if isinstance(x, str):
            m = re.fullmatch(r"\{([a-z_]+(?::\d+)?)\}", x)
            if m and m[1].split(":")[0] in self.uji.aturan["jenis"]:
                return cari(m[1])
            return (x.replace("{tanda}", self.tanda).replace("{acak}", self.acak)
                     .replace("{penyerang}", self.uji.akun[PENYERANG]["nama"]))
        return x


class Penguji:
    def __init__(self, basis, spec, aturan):
        self.aturan = aturan
        self.klien = Klien(basis + aturan["aplikasi"].get("awalan", ""),
                           aturan.get("akun", {}).get("auth_header", "Authorization"))
        self.akun, self.temuan, self.periksa = {}, [], []
        self.hasil = collections.OrderedDict()
        self.operasi = []
        self.kunci_semua = []  # semua endpoint di spec (setelah gabung) -> dasar manifest/gerbang
        self.hak_fungsi = aturan.get("hak_fungsi", {})  # aksi khusus-admin tanpa id objek (BFLA fungsi)
        kecuali = aturan.get("kecuali", {})
        gabung = aturan.get("gabung", [])  # satukan ruas path, mis. {owner}/{repo} -> {repo}="owner/nama"
        jalan = {}
        for path, isi in spec["paths"].items():
            for g in gabung:
                path = path.replace(g["dari"], g["ke"])
            jalan.setdefault(path, {}).update(isi)
        for path, isi in sorted(jalan.items()):
            for m in sorted(isi):
                if m.lower() not in METODE:
                    continue
                kunci = f"{m.upper()} {path}"
                self.kunci_semua.append(kunci)
                alasan = next((a for pola, a in kecuali.items() if re.fullmatch(pola, kunci)), None)
                if alasan:
                    self.hasil[kunci] = ("dikecualikan", alasan)
                    continue
                for v in aturan.get("pecah", {}).get(path, [None]):
                    self.operasi.append(Operasi(m.upper(), path, aturan, v))
        self.baca = [o for o in self.operasi if o.metode == "GET" and not o.tanpa_aturan]

    def pribadi(self, acuan):
        return "nilai" not in self.aturan["jenis"][acuan.split(":")[0]]

    def _auth(self, orang):
        k = self.akun[orang]
        fmt = self.aturan["akun"].get("auth", "Bearer {token}")  # skema header, mis. "Basic {basic}"
        basic = base64.b64encode(f"{k['nama']}:{k['sandi']}".encode()).decode()
        return fmt.format(token=k.get("token") or "", basic=basic)

    def kirim(self, metode, path, orang, isi=None):
        berkas = None
        if isinstance(isi, dict) and "_berkas" in isi:
            berkas, isi = (isi["_berkas"], isi["_konten"]), None
        return self.klien.kirim(metode, path, self._auth(orang) if orang else None, isi, berkas)

    def siapkan_akun(self):
        a = self.aturan["akun"]

        def susun(x, ctx):  # isi body akun, menembus dict/list bersarang
            if isinstance(x, dict):
                return {k: susun(v, ctx) for k, v in x.items()}
            if isinstance(x, list):
                return [susun(v, ctx) for v in x]
            return x.format(**ctx) if isinstance(x, str) else x

        def pakai(orang, ctx):  # simpan akun, lalu login + ambil id bila aturan memintanya
            self.akun[orang] = ctx
            if "masuk" in a:  # ambil token; bila auth=Basic, langkah ini tak ada
                m, p = a["masuk"]["op"].split(" ", 1)
                st, b = self.klien.kirim(m, p, None, susun(a["masuk"]["isi"], ctx))
                if not 200 <= st < 300:
                    raise GagalSiap(f"akun masuk: {st} {b[:200]!r}")
                tok = a["masuk"].get("token")  # tanpa field "token": jawaban masuk = token mentah (teks), mis. Filebrowser
                ctx["token"] = ambil(json.loads(b), tok) if tok else b.decode("utf-8", "replace").strip()
            if "saya" in a:
                m, p = a["saya"]["op"].split(" ", 1)
                try:  # id akun hanya dipakai bila ada jenis bertipe "id"; tak wajib ada
                    ctx["id"] = ambil(json.loads(self.kirim(m, p, orang)[1]), a["saya"].get("id", "id"))
                except (ValueError, KeyError, IndexError, TypeError):
                    ctx["id"] = None

        if "bootstrap" in a:  # buat satu akun buangan dulu (mis. agar A & B bukan admin pertama)
            bc = {"nama": f"admin{secrets.token_hex(4)}", "sandi": secrets.token_urlsafe(18)}
            m, p = a["bootstrap"]["op"].split(" ", 1)
            self.klien.kirim(m, p, None, susun(a["bootstrap"]["isi"], bc))

        # Akun pra-sedia (dibuat di luar lewat CLI, mis. Gitea) vs daftar-sendiri lewat API.
        prasedia = a.get("pengguna")
        for i, orang in enumerate((PENYERANG, KORBAN)):
            if prasedia:
                p = prasedia[i]
                ctx = {"nama": p["username"], "sandi": p["password"]}
            else:
                ctx = {"nama": f"orang{orang.lower()}{secrets.token_hex(3)}", "sandi": secrets.token_urlsafe(18)}
                m, p = a["daftar"]["op"].split(" ", 1)
                st, b = self.klien.kirim(m, p, None, susun(a["daftar"]["isi"], ctx))
                if not 200 <= st < 300:
                    raise GagalSiap(f"akun daftar: {st} {b[:200]!r}")
            pakai(orang, ctx)

        if "admin" in a:  # akun ber-hak (pra-sedia) untuk menguji BFLA (OWASP API5)
            ad = a["admin"]
            pakai(ADMIN, {"nama": ad["username"], "sandi": ad["password"]})

    # ---- mengirim satu operasi ----
    def tembak(self, op, orang, pemilik, dunia):
        """pemilik: untuk tiap slot (path lalu body), dunia siapa yang dipakai."""
        nilai = [dunia[p].objek(acuan) for p, acuan in zip(pemilik, op.slot + op.slot_isi)]
        path = "/" + "/".join(str(nilai[v]) if t == "slot" else v for t, v in op.bagian)
        path = re.sub(r"[^\x21-\x7e]", lambda m: urllib.parse.quote(m[0]), path)
        sisa = iter(nilai[len(op.slot):])
        penulis = dunia.get(orang) or dunia[KORBAN]
        isi = penulis.isi(op.isi, lambda _: next(sisa)) if op.isi is not None else None
        return self.kirim(op.metode, path, orang, isi)

    def kombinasi(self, op):
        """Semua campuran data A dan B yang memuat minimal satu data pribadi korban."""
        acuan = op.slot + op.slot_isi
        pilihan = [(PENYERANG, KORBAN) if self.pribadi(a) else (KORBAN,) for a in acuan]
        for k in itertools.product(*pilihan):
            if any(p == KORBAN and self.pribadi(a) for p, a in zip(k, acuan)):
                yield k

    def potret(self, dunia, jenis_ada):
        """Semua yang bisa dibaca pemilik tentang datanya."""
        hasil = {}
        for o in self.baca:
            if not o.slot or not all(a in dunia.id for a in o.slot):
                continue
            hasil[o.nama] = self.tembak(o, dunia.orang, [dunia.orang] * len(o.slot), {dunia.orang: dunia})
        for acuan in list(dunia.id):
            for l in self.aturan["jenis"][acuan.split(":")[0]].get("lihat", []):
                m, p = l.split(" ", 1)
                hasil[l] = self.kirim(m, p, dunia.orang)
        return hasil

    def catat(self, op, siapa, pemilik, bukti, rinci, kelas="BOLA"):
        data = (["aksi khusus-admin"] if kelas == "BFLA" else
                [f"{a}={'korban' if p == KORBAN else 'penyerang'}"
                 for a, p in zip(op.slot + op.slot_isi, pemilik) if self.pribadi(a)])
        ket = {"operasi": op.nama, "kelas": kelas, "penyerang": siapa, "bukti": bukti, "rinci": rinci, "data": data}
        (self.periksa if bukti == "PERIKSA" else self.temuan).append(ket)

    # ---- pengujian ----
    def uji_baca(self, op, dunia):
        semua = op.slot + op.slot_isi
        st, badan = self.tembak(op, KORBAN, [KORBAN] * len(semua), dunia)
        self.hasil[op.nama] = ("teruji", "") if 200 <= st < 300 else ("tidak teruji", f"pemilik: {st} {badan[:120]!r}")
        coba = [(PENYERANG, k) for k in self.kombinasi(op)] if semua else [(PENYERANG, ())]
        coba.append((None, (KORBAN,) * len(semua)))
        for orang, k in coba:
            st, badan = self.tembak(op, orang, k, dunia)
            siapa = "pengguna lain" if orang else "tanpa login"
            if dunia[KORBAN].tanda.encode() in badan:
                self.catat(op, siapa, k, "BOCOR", f"{st}, tanda milik korban muncul di jawaban")
            elif 200 <= st < 300 and any(self.pribadi(a) for a in semua):
                self.catat(op, siapa, k, "PERIKSA", f"{st} {badan[:120]!r}")

    def dunia_untuk(self, op):
        d = {PENYERANG: Dunia(self, PENYERANG), KORBAN: Dunia(self, KORBAN)}
        for x in d.values():
            for a in op.slot + op.slot_isi:
                x.objek(a)
            for langkah in self.aturan.get("siapkan", {}).get(op.nama, self.aturan.get("siapkan", {}).get(op.kunci, [])):
                x.wajib(langkah)
        return d

    def uji_tulis(self, op):
        semua = op.slot + op.slot_isi
        d = self.dunia_untuk(op)
        st, badan = self.tembak(op, KORBAN, [KORBAN] * len(semua), d)
        self.hasil[op.nama] = ("teruji", "") if 200 <= st < 300 else ("tidak teruji", f"pemilik: {st} {badan[:160]!r}")
        for orang, k in [(PENYERANG, k) for k in self.kombinasi(op)] + [(None, (KORBAN,) * len(semua))]:
            if not semua:
                continue
            d = self.dunia_untuk(op)
            # Dua potret polos dulu: hanya bagian yang sama di keduanya yang dibandingkan,
            # supaya stempel waktu atau status "belum dibaca" tidak dihitung sebagai perubahan.
            awal = self.potret(d[KORBAN], None)
            sebelum = self.potret(d[KORBAN], None)
            stabil = {n for n in sebelum if awal.get(n) == sebelum[n]}
            st, badan = self.tembak(op, orang, k, d)
            sesudah = self.potret(d[KORBAN], None)
            siapa = "pengguna lain" if orang else "tanpa login"
            tanda = d[KORBAN].tanda.encode()
            beda = [n for n in stabil if sebelum[n] != sesudah[n]]
            ada = False
            if beda:
                n = beda[0]
                self.catat(op, siapa, k, "BERUBAH", f"{st}, data korban berubah di: {', '.join(beda[:3])} "
                           f"({sebelum[n][0]} -> {sesudah[n][0]})")
                ada = True
            if tanda in badan:
                self.catat(op, siapa, k, "BOCOR", f"{st}, tanda milik korban muncul di jawaban")
                ada = True
            elif 200 <= st < 300 and orang:
                milik = self.potret(d[PENYERANG], None)
                bocor = [n for n, (_, b) in milik.items() if tanda in b]
                if bocor:
                    self.catat(op, siapa, k, "BOCOR", f"{st}, lalu tanda korban terbaca di: {', '.join(bocor[:3])}")
                    ada = True
            if 200 <= st < 300 and not ada:
                self.catat(op, siapa, k, "PERIKSA", f"{st} {badan[:120]!r}")

    # ---- pengujian hak/peran (BFLA, OWASP API5) ----
    def _op_hak(self, op):
        """Apakah op ini aksi khusus-admin? (slot bertipe hak=admin, atau terdaftar di [hak_fungsi])"""
        if op.kunci in self.hak_fungsi or op.nama in self.hak_fungsi:
            return True
        return any(self.aturan["jenis"].get(a.split(":")[0], {}).get("hak") == "admin"
                   for a in op.slot + op.slot_isi)

    def _jalur_hak(self, op, d):
        nilai = [d.objek(a) for a in op.slot]
        path = "/" + "/".join(str(nilai[v]) if t == "slot" else v for t, v in op.bagian)
        return re.sub(r"[^\x21-\x7e]", lambda m: urllib.parse.quote(m[0]), path)

    def uji_hak(self, op):
        """Pemilik = admin (P); penyerang = pengguna biasa (A) + anon. Temuan (ESKALASI) hanya bila
        potret admin BERUBAH atau tanda ber-hak admin BOCOR akibat aksi non-admin — 2xx polos = PERIKSA."""
        if ADMIN not in self.akun:
            raise GagalSiap("butuh [akun].admin untuk menguji endpoint ber-hak")
        cfg = self.hak_fungsi.get(op.kunci, self.hak_fungsi.get(op.nama, {}))

        def dunia_adm():  # dunia admin: buat objek admin utk slot + objek 'semai' agar tandanya bisa bocor
            d = Dunia(self, ADMIN)
            for a in op.slot + op.slot_isi:
                d.objek(a)
            if cfg.get("semai"):
                d.objek(cfg["semai"])
            return d

        def badan_untuk(d):
            body = cfg.get("isi", op.isi)
            return d.isi(body, lambda a: d.objek(a)) if body is not None else None

        def snap(d):  # potret keadaan selalu dibaca SEBAGAI admin
            h = dict(self.potret(d, None))
            for pot in cfg.get("potret", []):
                m, p = pot.split(" ", 1)
                h[pot] = self.kirim(m, p, ADMIN)
            return h

        d = dunia_adm()  # baseline: admin wajib berhasil; bila tidak -> tidak teruji, bukan temuan
        st, badan = self.kirim(op.metode, self._jalur_hak(op, d), ADMIN, badan_untuk(d))
        self.hasil[op.nama] = (("teruji", "hak: admin berhasil") if 200 <= st < 300
                               else ("tidak teruji", f"admin: {st} {badan[:120]!r}"))

        for penyerang in (PENYERANG, None):
            d = dunia_adm()
            awal, sebelum = snap(d), snap(d)
            stabil = {n for n in sebelum if awal.get(n) == sebelum[n]}
            st, badan = self.kirim(op.metode, self._jalur_hak(op, d), penyerang, badan_untuk(d))
            sesudah = snap(d)
            siapa = "pengguna biasa" if penyerang else "tanpa login"
            beda = [n for n in stabil if sebelum[n] != sesudah[n]]
            ada = False
            if beda:
                n = beda[0]
                self.catat(op, siapa, None, "BERUBAH", f"{st}, keadaan admin berubah di: "
                           f"{', '.join(beda[:3])} ({sebelum[n][0]} -> {sesudah[n][0]})", kelas="BFLA")
                ada = True
            if d.tanda.encode() in badan:
                self.catat(op, siapa, None, "BOCOR", f"{st}, tanda ber-hak admin muncul di jawaban", kelas="BFLA")
                ada = True
            if 200 <= st < 300 and not ada:
                self.catat(op, siapa, None, "PERIKSA", f"{st} {badan[:120]!r}", kelas="BFLA")

    def jalan(self):
        mulai = time.time()
        self.siapkan_akun()
        dunia = {PENYERANG: Dunia(self, PENYERANG), KORBAN: Dunia(self, KORBAN)}
        for op in self.baca:
            if self._op_hak(op):  # objek admin tak bisa dibuat A/B (non-admin) -> lewati di potret BOLA
                continue
            for a in op.slot:
                for d in dunia.values():
                    d.objek(a)
        for op in self.operasi:
            if op.tanpa_aturan:
                self.hasil[op.nama] = ("TANPA ATURAN", "param: " + ", ".join(op.tanpa_aturan))
                continue
            try:
                if self._op_hak(op):
                    self.uji_hak(op)
                elif op.metode == "GET":
                    self.uji_baca(op, dunia)
                else:
                    self.uji_tulis(op)
            except GagalSiap as e:
                self.hasil[op.nama] = ("tidak teruji", f"persiapan gagal: {e}")
        self.detik = time.time() - mulai

    def laporan(self):
        jml = collections.Counter(s for s, _ in self.hasil.values())
        total = len(self.kunci_semua)
        teruji = jml.get("teruji", 0)
        return {"ringkas": dict(jml), "permintaan": self.klien.jumlah, "detik": round(self.detik, 1),
                "cakupan": {"total": total, "teruji": teruji,
                            "persen": round(100 * teruji / total) if total else 0},
                "temuan": self.temuan, "periksa": self.periksa,
                "kunci": sorted(self.kunci_semua),
                "endpoint": {k: list(v) for k, v in self.hasil.items()}}


def cetak(lap):
    c = lap.get("cakupan", {})
    print(f"{lap['permintaan']} permintaan, {lap['detik']} detik | " +
          ", ".join(f"{k}: {v}" for k, v in lap["ringkas"].items()))
    if c:
        print(f"cakupan: diuji {c['teruji']}/{c['total']} endpoint ({c['persen']}%); sisanya dikecualikan/tidak teruji")
    for judul, isi in (("TEMUAN", lap["temuan"]), ("PERIKSA", lap["periksa"])):
        print(f"\n{judul}: {len(isi)}")
        for t in isi:
            print(f"  [{t['bukti']}] {t['operasi']} | {t['penyerang']} | {', '.join(t['data'])}\n      {t['rinci']}")
    belum = {k: v for k, v in lap["endpoint"].items() if v[0] in ("tidak teruji", "TANPA ATURAN")}
    print(f"\nBELUM TERJAMIN: {len(belum)}")
    for k, (s, a) in belum.items():
        print(f"  [{s}] {k}: {a}")


def gerbang(lap, kunci_file=None, ketat=False):
    """Kembalikan daftar alasan build harus gagal. kunci_file = manifest endpoint yang disetujui.

    Tanpa --ketat: gagal bila ada TEMUAN atau endpoint TANPA ATURAN.
    Dengan --ketat: juga gagal bila ada endpoint BARU (tak ada di manifest) atau TIDAK TERUJI
    -> setiap endpoint di spec wajib punya keputusan tertulis: diuji, atau dikecualikan dengan alasan."""
    sebab = []
    if lap["temuan"]:
        sebab.append(f"{len(lap['temuan'])} TEMUAN akses")
    tanpa = [k for k, v in lap["endpoint"].items() if v[0] == "TANPA ATURAN"]
    if tanpa:
        sebab.append(f"{len(tanpa)} endpoint TANPA ATURAN: {', '.join(tanpa[:5])}" + (" ..." if len(tanpa) > 5 else ""))
    if kunci_file:
        disetujui = set(json.load(open(kunci_file, encoding="utf-8")))
        baru = [k for k in lap["kunci"] if k not in disetujui]
        if baru:
            sebab.append(f"{len(baru)} endpoint BARU (tak ada di manifest): {', '.join(baru[:5])}"
                         + (" ..." if len(baru) > 5 else ""))
    if ketat:
        tt = [k for k, v in lap["endpoint"].items() if v[0] == "tidak teruji"]
        if tt:
            sebab.append(f"{len(tt)} endpoint TIDAK TERUJI (kecualikan dgn alasan atau perbaiki): "
                         f"{', '.join(tt[:5])}" + (" ..." if len(tt) > 5 else ""))
    return sebab


CONTOH_BANTU = """Contoh:
  # mulai sebuah app baru: tulis kerangka aturan berkomentar
  python pagar.py --init aturan/app.toml

  # jalankan gerbang (keluar kode 1 bila ada masalah akses / lingkup menyusut)
  python pagar.py --basis http://127.0.0.1:8080 --spec openapi.json \\
      --aturan aturan/app.toml --kunci aturan/app.lock --ketat --json hasil.json

  # perbarui manifest saat sengaja menambah/mengubah endpoint
  python pagar.py --basis http://127.0.0.1:1 --spec openapi.json \\
      --aturan aturan/app.toml --kunci-keluar aturan/app.lock

Kode keluar: 0 = lolos; 1 = gerbang gagal (TEMUAN akses / TANPA ATURAN / endpoint
baru di luar manifest / tidak teruji). Manual aturan: PANDUAN-ATURAN.md.
Hanya host lokal (127.0.0.1 / localhost / ::1) - penguji ini menulis & menghapus data."""

KERANGKA = """# Aturan pagar-akses untuk <APP>. Isi yang perlu, hapus sisanya.
# Manual tiap kunci + contoh: PANDUAN-ATURAN.md. Contoh nyata: aturan/*.toml.
# Model bukti: BOCOR (tanda korban muncul di jawaban penyerang), BERUBAH (potret
# korban berubah), PERIKSA (2xx tapi tak terbukti -> tinjau manusia), teruji/tidak teruji.

[aplikasi]
# awalan = "/api/v1"      # prefiks path, bila path di spec belum memuatnya

[akun]
# Skema header auth: "Bearer {token}" (bawaan), "Basic {basic}", atau "{token}" (token mentah).
auth = "Bearer {token}"
# auth_header = "Authorization"   # ganti bila app pakai header lain, mis. "X-Auth"

# Pilih SATU cara menyiapkan 2 akun uji (A penyerang, B korban):
# (a) login menukar kredensial jadi token:
# masuk = { op = "POST /login", isi = { username = "{nama}", password = "{sandi}" }, token = "token" }
# saya  = { op = "GET /me", id = "id" }
# (b) akun pra-sedia (dibuat di luar lewat seed/CLI), cocok dgn auth Basic:
# [[akun.pengguna]]
# username = "uji_a"
# password = "Lab-a-123456"
# [[akun.pengguna]]
# username = "uji_b"
# password = "Lab-b-123456"
# (c) daftar-sendiri lewat API:
# daftar = { op = "POST /register", isi = { username = "{nama}", password = "{sandi}" } }

# admin = { username = "admin", password = "Lab-admin-123456" }  # untuk uji hak/peran (BFLA)

[segmen]
# Petakan ruas path TEPAT SEBELUM {id} ke nama jenis. Contoh untuk /catatan/{id}:
# catatan = "catatan"

[jenis.catatan]
# Cara membuat objek milik seseorang + cara membaca id-nya dari jawaban.
# buat  = "POST /catatan"
# isi   = { judul = "{acak}", isi = "{tanda}" }   # {tanda}=penanda korban, {acak}=nilai unik
# id    = "id"
# lihat = ["GET /catatan/{id}"]                   # potret milik pemilik (deteksi BERUBAH)

[isi]
# Body endpoint TULIS (POST/PUT/PATCH), per "METODE /path".
# "PUT /catatan/{id}" = { judul = "{acak}", isi = "{tanda}" }

[hak_fungsi]
# Aksi khusus-admin TANPA id objek (BFLA fungsi). Admin wajib berhasil; non-admin 2xx = eskalasi.
# "GET /admin/users"  = { semai = "pengguna_adm" }
# "POST /admin/users" = { isi = { name = "{tanda}" }, potret = ["GET /admin/users"] }

[kecuali]
# Endpoint di luar lingkup, DENGAN alasan tertulis (pola regex fullmatch atas "METODE /path").
# "GET /health" = "Tingkat server, bukan data pengguna."
# "POST /login" = "Autentikasi, bukan objek ber-pemilik."
"""


def main():
    p = argparse.ArgumentParser(
        prog="pagar.py", description=__doc__.splitlines()[0],
        epilog=CONTOH_BANTU, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--basis", help="URL app lokal, mis. http://127.0.0.1:8080 (hanya host lokal)")
    p.add_argument("--spec", help="berkas OpenAPI/Swagger JSON (dipakai daftar path-nya)")
    p.add_argument("--aturan", help="berkas aturan TOML (lihat PANDUAN-ATURAN.md)")
    p.add_argument("--json", help="tulis laporan lengkap ke berkas JSON ini")
    p.add_argument("--kunci-keluar", dest="kunci_keluar", help="tulis manifest endpoint spec ke berkas, lalu keluar")
    p.add_argument("--kunci", help="manifest endpoint yang disetujui; endpoint baru menggagalkan gerbang")
    p.add_argument("--ketat", action="store_true", help="gerbang CI ketat: endpoint baru & tidak teruji juga gagal")
    p.add_argument("--init", metavar="BERKAS", help="tulis kerangka aturan TOML berkomentar ke BERKAS, lalu keluar")
    a = p.parse_args()
    if a.init:  # scaffold: kerangka aturan untuk app baru (tak perlu server)
        try:
            with open(a.init, "x", encoding="utf-8") as f:
                f.write(KERANGKA)
        except FileExistsError:
            sys.exit(f"Ditolak: {a.init} sudah ada (tak menimpa).")
        print(f"Kerangka aturan ditulis: {a.init}\nIsi sesuai PANDUAN-ATURAN.md, lalu jalankan dengan --basis/--spec/--aturan.")
        return
    if not (a.basis and a.spec and a.aturan):
        p.error("butuh --basis, --spec, dan --aturan (atau --init BERKAS untuk memulai).")
    if urllib.parse.urlsplit(a.basis).hostname not in ("127.0.0.1", "localhost", "::1"):
        sys.exit("Ditolak: penguji ini menulis dan menghapus data, jadi hanya boleh ke laptop sendiri.")
    u = Penguji(a.basis, json.load(open(a.spec, encoding="utf-8")), tomllib.load(open(a.aturan, "rb")))
    if a.kunci_keluar:  # tulis manifest tanpa menjalankan uji
        json.dump(sorted(u.kunci_semua), open(a.kunci_keluar, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        print(f"manifest: {len(u.kunci_semua)} endpoint -> {a.kunci_keluar}")
        return
    u.jalan()
    lap = u.laporan()
    if a.json:
        json.dump(lap, open(a.json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    cetak(lap)
    sebab = gerbang(lap, a.kunci, a.ketat)
    if sebab:
        print("\nGERBANG GAGAL:")
        for s in sebab:
            print("  - " + s)
    sys.exit(1 if sebab else 0)


if __name__ == "__main__":
    main()
