"""Minta AI menyusun DRAF aturan pagar-akses dari digest spec + rujukan format.

Uji inti tesis: "pakai AI SEKALI untuk menyusun aturan, lalu jalankan konfirmer gratis selamanya."
Ukur token & waktu drafting. Kunci dibaca dari lingkungan (HOLVER_API_KEY), bukan ditanam.

  python susun_aturan.py <format_aturan.md> <digest.txt> [model]
Keluaran: aturan-ai.toml (TOML mentah) + susun-meta.json (token/waktu).

Digest dibuat mekanis dari OpenAPI (path+metode+nama-field-body); lihat PEMBANDING-ATURAN-AI.md.
"""
import json, os, re, sys, time, urllib.request

BASE = os.environ.get("HOLVER_BASE", "https://api.holver.id/v1")
KEY = os.environ.get("HOLVER_API_KEY")
if not KEY:
    sys.exit("Set HOLVER_API_KEY di lingkungan dulu.")

SYS = ("Kamu menulis berkas aturan TOML untuk alat uji broken-access-control 'pagar-akses'. "
       "Ikuti PERSIS format yang diberikan. Keluaran hanya TOML yang valid, tanpa penjelasan.")
TUGAS = (
    "Sekarang tulis berkas aturan TOML **lengkap** untuk aplikasi (sebuah manajer proyek/tugas) "
    "yang daftar endpoint-nya ada di bawah. Tujuan: menguji akses silang pemilik (A pakai id milik B) "
    "pada objek data per-pengguna (project, task, comment, label, attachment, dst). "
    "Modelkan tipe data yang perlu dibuat agar bisa diuji. Registrasi/login: "
    "POST /register, POST /login (field token di jawaban bernama 'token'), GET /user (id di field 'id'). "
    "Kecualikan DENGAN ALASAN jujur: endpoint tingkat-server, akun sendiri (/user*), pencarian pengguna, "
    "daftar statis, dan apa pun yang butuh entitas/penyedia luar (OIDC, tim/pengguna lain, filter/webhook/"
    "token/langganan tersimpan, unggahan latar). Setiap endpoint di daftar wajib: diuji (lewat jenis/isi) "
    "atau cocok salah satu regex [kecuali]. Keluarkan HANYA TOML.\n\nDAFTAR ENDPOINT:\n")


def chat(user, model):
    body = json.dumps({"model": model, "messages": [{"role": "system", "content": SYS},
                       {"role": "user", "content": user}], "temperature": 0.1,
                       "max_tokens": 4000, "stream": False}).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + KEY,
                                          "Content-Type": "application/json", "User-Agent": "pagar/1.0"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=240) as r:
        j = json.load(r)
    return j["choices"][0]["message"]["content"], j.get("usage", {}), round(time.time() - t, 1)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("pakai: python susun_aturan.py <format_aturan.md> <digest.txt> [model]")
    fmt = open(sys.argv[1], encoding="utf-8").read()
    digest = open(sys.argv[2], encoding="utf-8").read()
    model = sys.argv[3] if len(sys.argv) > 3 else "gpt-6.1-terra"
    txt, usage, dt = chat(fmt + "\n\n---\n\n" + TUGAS + digest, model)
    m = re.search(r"```(?:toml)?\s*(.*?)```", txt, re.S)
    toml = (m.group(1) if m else txt).strip()
    open("aturan-ai.toml", "w", encoding="utf-8").write(toml + "\n")
    json.dump({"model": model, "usage": usage, "detik": dt, "panjang_toml": len(toml)},
              open("susun-meta.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"usage={usage} | {dt}s | TOML {len(toml)} char -> aturan-ai.toml")
