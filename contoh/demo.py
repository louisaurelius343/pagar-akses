"""One-command demo: python contoh/demo.py

Starts a tiny notes API on 127.0.0.1 (the one used by the test suite), first with a planted
access-control bug, then with the bug fixed, and runs pagar.py against both. Nothing to download.
"""
import pathlib, sys

AKAR = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(AKAR), str(AKAR / "uji")]
from test_pagar import periksa  # noqa: E402  (app mini + aturan yang sama dengan uji)

BUKTI = {"BOCOR": "LEAKED", "BERUBAH": "CHANGED"}
AKTOR = {"pengguna lain": "another user", "pengguna biasa": "regular user", "tanpa login": "anonymous"}


def tampil(judul, *celah):
    lap = periksa(*celah)
    print(f"\n{judul}")
    print(f"  {lap['cakupan']['teruji']} of {lap['cakupan']['total']} endpoints tested, {lap['permintaan']} requests")
    for t in lap["temuan"]:
        print(f"  [{BUKTI[t['bukti']]}] {t['operasi']}  by {AKTOR[t['penyerang']]}")
    print(f"  findings: {len(lap['temuan'])} -> gate {'FAILS' if lap['temuan'] else 'passes'}")
    return len(lap["temuan"])


if __name__ == "__main__":
    rentan = tampil("Vulnerable build: DELETE accepts a note id under the wrong notebook", "induk-DELETE")
    aman = tampil("Fixed build: the parent notebook is checked")
    sys.exit(0 if rentan == 1 and aman == 0 else 1)
