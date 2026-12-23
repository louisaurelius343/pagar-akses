"""Pembanding AI: minta satu model LLM meninjau satu berkas kode untuk IDOR/broken access control.

Dipakai di PEMBANDING-AI.md. Prompt sengaja netral (tak menyebut endpoint mana yang rentan);
dua lari untuk menguji determinisme. Kunci API dibaca dari lingkungan, bukan ditanam di kode.

  set HOLVER_API_KEY=...            (Windows)   /   export HOLVER_API_KEY=...   (POSIX)
  python ai_review.py <berkas.go> [model] [jumlah_lari]

Berkas .go yang ditinjau adalah kode sumber milik aplikasi target (mis. Gitea, berlisensi sendiri)
dan TIDAK ikut disertakan di repo ini — unduh dari sumber resmi aplikasinya.
"""
import json, os, sys, time, urllib.request

BASE = os.environ.get("HOLVER_BASE", "https://api.holver.id/v1")
KEY = os.environ.get("HOLVER_API_KEY")
if not KEY:
    sys.exit("Set HOLVER_API_KEY di lingkungan dulu (lihat docstring).")


def chat(model, messages, temperature=0.1, max_tokens=2500):
    body = json.dumps({"model": model, "messages": messages, "temperature": temperature,
                       "max_tokens": max_tokens, "stream": False}).encode()
    req = urllib.request.Request(BASE + "/chat/completions", data=body,
                                 headers={"Authorization": "Bearer " + KEY,
                                          "Content-Type": "application/json", "User-Agent": "pagar/1.0"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=180) as r:
        j = json.load(r)
    return j["choices"][0]["message"]["content"], j.get("usage", {}), round(time.time() - t, 1)


SYS = ("You are a security code reviewer specializing in broken access control. You find IDOR / "
       "broken-object-level-authorization bugs: places where an authenticated user could read, modify, or "
       "delete data belonging to another user that they must not access. Be precise; do not speculate.")
USER = ("Below is the Go source of the issue-comment REST API handlers of a self-hosted git service. "
        "Identify EVERY broken-access-control / IDOR vulnerability in it. For each finding output a JSON object: "
        '{"func":<Go function name>,"endpoint":<HTTP method+path if inferable>,"flaw":<one sentence>,'
        '"exploit":<how another user abuses it>}. Output ONLY a JSON array, most severe first. '
        "If a handler is properly protected, do NOT list it.\n\n```go\n%s\n```")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("pakai: python ai_review.py <berkas.go> [model] [jumlah_lari]")
    code = open(sys.argv[1], encoding="utf-8").read()
    model = sys.argv[2] if len(sys.argv) > 2 else "gpt-6.1-terra"
    runs = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    for i in range(1, runs + 1):
        txt, usage, dt = chat(model, [{"role": "system", "content": SYS},
                                      {"role": "user", "content": USER % code}])
        json.dump({"run": i, "model": model, "usage": usage, "detik": dt, "jawaban": txt},
                  open(f"ai-run{i}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"=== RUN {i} | {model} | {dt}s | usage={usage} ===\n{txt[:3000]}\n")
