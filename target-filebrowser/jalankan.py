"""Luncurkan File Browser lokal, jalankan pagar-akses, simpan + cetak hasil (temuan DIKUNCI)."""
import json, os, sys, tomllib

SINI = os.path.dirname(os.path.abspath(__file__))
AKAR = os.path.dirname(SINI)
sys.path.insert(0, AKAR)
sys.path.insert(0, SINI)
import pagar  # noqa: E402
import filebrowser  # noqa: E402

with filebrowser.nyala() as base:
    with open(os.path.join(SINI, "spec.json"), encoding="utf-8") as f:
        spec = json.load(f)
    with open(os.path.join(AKAR, "aturan", "filebrowser.toml"), "rb") as f:
        aturan = tomllib.load(f)
    p = pagar.Penguji(base, spec, aturan)
    p.jalan()
    lap = p.laporan()
    pagar.cetak(lap)
    with open(os.path.join(SINI, "hasil-filebrowser.json"), "w", encoding="utf-8") as f:
        json.dump(lap, f, ensure_ascii=False, indent=2)
    print("\n--- TEMUAN (terkunci) ---")
    for t in lap["temuan"]:
        print(f"  [{t['bukti']}] {t['operasi']} oleh {t['penyerang']} — {t['rinci']}")
    if not lap["temuan"]:
        print("  (tak ada temuan)")
    print(f"\nendpoint diuji: {[k for k,v in lap['endpoint'].items() if v[0]=='teruji']}")
    print(f"tidak teruji: {[(k,v[1][:80]) for k,v in lap['endpoint'].items() if v[0]=='tidak teruji']}")
