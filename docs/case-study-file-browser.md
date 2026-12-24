# Case study: deleting someone else's share link

**App:** File Browser 2.23.0, a self-hosted web file manager. **Flaw:** any logged-in user allowed to share could delete another
user's share link. **Status:** already public as [CVE-2025-64523](https://github.com/filebrowser/filebrowser/security/advisories/GHSA-6cqf-cfhv-659g)
and fixed in 2.45.1. I tested an old version on my own machine with fake data.

## The question

File Browser gives each user their own folder. The same path, such as `/notes.txt`, points to a different file for each
user. So trying "user A opens user B's path" only opens A's own file and proves nothing.

I looked for something that identifies one object across all users. In the 23 endpoints I listed, there was one: the
**hash of a share link**. That left a single endpoint worth testing for this kind of flaw:

```
DELETE /api/share/{hash}
```

The other 22 are excluded in the [rule file](../aturan/filebrowser.toml), each with a written reason.

## The test

The rule says how to create a share and how its owner can list their shares:

```toml
[jenis.share]
buat  = "POST /api/share/pagar.txt"   # create
id    = "hash"                        # what identifies it
lihat = ["GET /api/shares"]           # what the owner sees
```

pagar-akses then creates a share as user B, records B's list, sends the delete as user A, and reads B's list again.
Neither user is an admin. The output, translated from Indonesian:

```
18 requests, 0.3 seconds | excluded: 22, tested: 1

FINDINGS: 1
  [CHANGED] DELETE /api/share/{hash} | another user | share=victim
      200, victim data changed in: GET /api/shares
```

## Checking it without the tool

A finding from my own tool is not proof, so a [separate script](../bukti/filebrowser_gt.py) repeats it with plain HTTP
requests:

| Step | Response |
|---|---|
| B creates a share | `200` |
| A deletes it using B's hash | `200 OK` |
| B lists their shares | `[]`, the share is gone |

## Root cause

The handler in 2.23.0 deletes by hash and never asks who owns the share:

```go
err := d.store.Share.Delete(hash)
```

The [fix](https://github.com/filebrowser/filebrowser/commit/291223b3) loads the share first and compares its owner:

```go
if link.UserID != d.user.ID && !d.user.Perm.Admin {
    return http.StatusForbidden, nil
}
```

**Impact:** an attacker needs an account and the hash. The hash is part of the share link, so anyone who received the
link has it. The result is lost share links. The files themselves are not deleted or exposed.

## What I got wrong

I wrote the rule before reading any advisory. Afterwards I searched for one, did not find it, and published that the
flaw was "not catalogued". **That was wrong.** While preparing this page I went through the project's full advisory list
and found CVE-2025-64523, published on 11 November 2025, describing exactly this flaw.

So this is an independent rediscovery of a known flaw, not a new one. An AI assistant helped me write the rules, and I
cannot rule out that it had seen the advisory in its training data.

What I changed: a "not found" result from a search is now written as "I did not find one", with the source I checked.

## What I took from it

- Deciding what **not** to test was most of the work. Testing the path endpoints would have produced false alarms.
- `200 OK` was the correct-looking answer for a wrong action. Only the victim's own view showed the damage.
- One endpoint out of 23 is a small scope. This run says nothing about File Browser's other flaws.
