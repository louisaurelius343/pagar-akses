"""Nyalakan Grafana, jalankan pagar-akses, simpan hasil-grafana.json. UJI BUTA POSITIF (BFLA)."""
import json, pathlib, sys, tomllib
SINI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SINI)); sys.path.insert(0, str(SINI.parent))  # -I tak menaruh dir skrip di path
import grafana, pagar
aturan = tomllib.load(open(SINI.parent / "aturan" / "grafana.toml", "rb"))
with grafana.nyala() as basis:
    spec = json.load(open(SINI / "spec.json", encoding="utf-8"))
    u = pagar.Penguji(basis, spec, aturan); u.jalan(); lap = u.laporan()
out = SINI.parent / "hasil-grafana.json"
json.dump(lap, open(out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("ringkas:", lap["ringkas"], "| cakupan:", lap["cakupan"], "| permintaan:", lap["permintaan"])
print("\n=== TEMUAN (TERKUNCI, sebelum baca advisory/sumber) ===")
seen = set()
for t in lap["temuan"]:
    k = (t["operasi"], t["bukti"], t["penyerang"])
    if k in seen: continue
    seen.add(k); print(f"  [{t['bukti']}] {t['operasi']} | {t['penyerang']} | kelas={t.get('kelas')}")
    print(f"     {t['rinci'][:150]}")
print(f"\nPERIKSA: {len(lap['periksa'])}")
for t in lap["periksa"]: print(f"  {t['operasi']} | {t['penyerang']} | {t['rinci'][:100]}")
print("\nendpoint (status tiap operasi):")
for k, v in lap["endpoint"].items():
    print(f"  [{v[0]}] {k}: {str(v[1])[:80]}")
