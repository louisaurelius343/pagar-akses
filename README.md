# pagar-akses

[![tests](https://github.com/louisaurelius343/pagar-akses/actions/workflows/pagar.yml/badge.svg)](https://github.com/louisaurelius343/pagar-akses/actions/workflows/pagar.yml)

**Can user A read or change user B's data? This tool answers by trying it, on every API endpoint you put in scope.**

*Pagar akses* is Indonesian for "access fence". [Baca dalam bahasa Indonesia](README.id.md).

Broken access control is number one in the OWASP Top 10, and it is hard to catch with ordinary tests because the
vulnerable response looks normal: `200 OK`, valid JSON, wrong person. pagar-akses creates data for a victim account,
attacks it from a second account and from no account, then checks whether the victim's data leaked or changed.

- One Python file, standard library only (Python 3.11+).
- No AI at run time. You describe the app once in a TOML file.
- Built to run in CI: the build fails on a finding, or when a new endpoint has no written decision.

## Try it in a minute

Nothing to install or download. This starts a tiny API on your machine, once with a planted bug and once fixed:

```
git clone https://github.com/louisaurelius343/pagar-akses.git
cd pagar-akses
python contoh/demo.py
```

```
Vulnerable build: DELETE accepts a note id under the wrong notebook
  16 of 18 endpoints tested, 339 requests
  [CHANGED] DELETE /buku/{b}/catatan/{c}  by another user
  findings: 1 -> gate FAILS

Fixed build: the parent notebook is checked
  16 of 18 endpoints tested, 336 requests
  findings: 0 -> gate passes
```

## How it decides

```mermaid
flowchart TD
    A[Create victim data<br/>with a random marker] --> B[Snapshot it<br/>as the victim]
    B --> C[Attack as another user<br/>and anonymously]
    C --> D{What happened?}
    D -->|marker in the response| L[BOCOR · leaked]
    D -->|snapshot changed| M[BERUBAH · changed]
    D -->|2xx, no evidence| P[PERIKSA · a human reviews]
    D -->|refused, no effect| N[no finding]
```

A status code alone is never a finding. In Vikunja, deleting someone else's share link returns
`200 Successfully deleted` while nothing is deleted. pagar-akses reports that as "review", not as a bug.

The owner must also succeed at the same action first. If not, the endpoint is reported as *not tested*, never as safe.

## Results on real applications

Seven open source apps, run locally with fake data. Each result was checked with separate raw HTTP requests.

| App | Endpoints tested | Result |
|---|---|---|
| Vikunja 2.1.0 | 26 of 147 | 2 known flaws found: CVE-2026-33313 (comments) and CVE-2026-35596 (labels). Neither is reported on 2.3.0 |
| File Browser 2.23.0 | 1 of 23 | 1 flaw found: any user could delete another user's share link (CVE-2025-64523). [Case study](docs/case-study-file-browser.md) |
| Gitea 1.18.0 | 6 of 309 | 1 flaw found: edit and delete comments in a private repo you cannot access |
| memos 26.11.3 | 12 of 95 | No finding, confirmed |
| Gotify 2.4.0 | 17 of 32 | No finding, confirmed |
| Grafana 8.5.0 (admin API subset) | 6 of 7 | No finding, confirmed |
| Gogs 0.12.3 (admin API subset) | 2 of 2 | No finding, confirmed |

No reported finding turned out to be false in these seven apps.

**How independent were these tests?** For Vikunja I had read the advisories first. For the other apps the rules were
written from the API description before opening any advisory. The Gitea flaw appeared only after I widened the scope to
a class of bug I was already looking for, so I count File Browser as the one blind find. An AI assistant helped write
the rules, so I cannot rule out that it had seen some of these flaws in its training data.

## Limits

- **It only tests what you model.** Coverage above is low on purpose for large apps. This is a regression guard for the
  endpoints you care about, not a scanner that finds everything.
- **Results depend on the app being stable.** In nine repeated runs per version, the findings were identical every time,
  but the number of testable endpoints was not: in 5 of 9 runs on Vikunja 2.1.0 and 1 of 9 on 2.3.0, one extra endpoint
  could not be tested. On 2.1.0 the app's own database locks under load: it sometimes fails to save data, or briefly
  answers `404` for data it has just created. Strict mode fails the build when an endpoint cannot be tested. A brief
  `404` during an attack could also hide a real flaw, so a clean result on an unstable app is weaker evidence.
- **It writes and deletes data**, so it refuses any host other than localhost. Use a development copy with fake data.
- Rule files, messages and most documents are in Indonesian for now.

## Use it on your own app

1. Copy `pagar.py` into your repo and run `python pagar.py --init aturan/app.toml`.
2. Describe your data types and how to create them. The [rule guide](PANDUAN-ATURAN.md) (Indonesian) covers every key,
   and [`aturan/`](aturan/) has seven real examples.
3. Start your app on localhost, then run:
   ```
   python pagar.py --basis http://127.0.0.1:PORT --spec openapi.json --aturan aturan/app.toml --json result.json
   ```
4. Add the CI gate from [`contoh/gerbang.yml`](contoh/gerbang.yml).

## Read more

| Document | What is in it |
|---|---|
| [Case study: File Browser](docs/case-study-file-browser.md) | One finding from rule to root cause, including a claim I had to correct |
| [HASIL.md](HASIL.md) | Full test log for every app (Indonesian) |
| [PEMBANDING-AI.md](PEMBANDING-AI.md) | Comparison with an LLM reviewing the source code (Indonesian) |
| [bukti/](bukti/) | Raw scripts that check each result without using pagar-akses |

Built by Louis Aurelius with an AI coding assistant (Claude). MIT license.
