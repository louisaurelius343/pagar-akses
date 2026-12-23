"""Menyalakan satu versi Vikunja, menjalankan pagar-akses, menyimpan hasil, mematikan server."""
import json, pathlib, sys, tomllib
SINI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SINI))
sys.path.insert(0, str(SINI.parent))
import vikunja, pagar

versi = sys.argv[1]
aturan = tomllib.load(open(SINI.parent / "aturan" / "vikunja.toml", "rb"))
with vikunja.nyala(versi) as basis:
    spec = json.load(open(SINI / f"v{versi}" / "openapi.json", encoding="utf-8"))
    u = pagar.Penguji(basis, spec, aturan)
    u.jalan()
    lap = u.laporan()
out = SINI.parent / f"hasil-{versi}.json"
json.dump(lap, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("=" * 70, "\nVikunja", versi)
pagar.cetak(lap)
print("tersimpan:", out)
