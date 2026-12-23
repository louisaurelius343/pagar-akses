"""Menyalakan Gitea, menjalankan pagar-akses (buta), menyimpan hasil, mematikan server."""
import json, pathlib, sys, tomllib, urllib.request
SINI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SINI)); sys.path.insert(0, str(SINI.parent))
import gitea, pagar

aturan = tomllib.load(open(SINI.parent / "aturan" / "gitea.toml", "rb"))
with gitea.nyala() as basis:
    spec = json.load(urllib.request.urlopen(basis + "/swagger.v1.json", timeout=20))
    u = pagar.Penguji(basis, spec, aturan)
    u.jalan()
    lap = u.laporan()
json.dump(lap, open(SINI.parent / "hasil-gitea.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("=" * 70, "\nGitea 1.18.0 (uji buta)")
pagar.cetak(lap)
