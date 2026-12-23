"""Nyalakan Gotify, jalankan pagar-akses, simpan hasil-gotify.json."""
import json, pathlib, sys, tomllib
SINI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SINI)); sys.path.insert(0, str(SINI.parent))
import gotify, pagar
aturan = tomllib.load(open(SINI.parent / "aturan" / "gotify.toml", "rb"))
with gotify.nyala() as basis:
    spec = json.load(open(SINI / "spec.json", encoding="utf-8"))
    u = pagar.Penguji(basis, spec, aturan); u.jalan(); lap = u.laporan()
out = SINI.parent / "hasil-gotify.json"
json.dump(lap, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("ringkas:", lap["ringkas"], "| cakupan:", lap["cakupan"], "| permintaan:", lap["permintaan"])
print("\n=== TEMUAN (TERKUNCI, sebelum baca advisory) ===")
seen=set()
for t in lap["temuan"]:
    k=(t["operasi"],t["bukti"])
    if k in seen: continue
    seen.add(k); print(f"  {t['bukti']} {t['operasi']} | {t['penyerang']} | {t.get('data')}")
    print(f"     {t['rinci'][:150]}")
print(f"\nPERIKSA: {len(lap['periksa'])}")
for t in lap["periksa"]: print(f"  {t['operasi']} | {t['penyerang']}")
print("\ntidak teruji / TANPA ATURAN:")
for k,v in lap["endpoint"].items():
    if v[0] in ("tidak teruji","TANPA ATURAN"): print(f"  {v[0]} {k}: {str(v[1])[:80]}")
