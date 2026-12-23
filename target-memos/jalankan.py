"""Menyalakan memos, menjalankan pagar-akses, menyimpan hasil, mematikan server."""
import json, pathlib, sys, tomllib
SINI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SINI)); sys.path.insert(0, str(SINI.parent))
import memos, pagar

aturan = tomllib.load(open(SINI.parent / "aturan" / "memos.toml", "rb"))
with memos.nyala() as basis:
    spec = json.load(open(SINI / "openapi.json", encoding="utf-8"))
    u = pagar.Penguji(basis, spec, aturan)
    u.jalan()
    lap = u.laporan()
json.dump(lap, open(SINI.parent / "hasil-memos.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("=" * 70, "\nmemos 26.11.3 (uji buta)")
pagar.cetak(lap)
