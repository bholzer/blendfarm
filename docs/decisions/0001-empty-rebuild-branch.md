# ADR 0001: Begin the replacement on an empty branch

Status: accepted by the user's implementation request, 2026-09-13.

The user requested a new, fresh, empty branch in `bholzer/blendfarm`. This replaces
the plan's alternative of building inside a new directory alongside Rails.

The local branch is `rebuild/serverless-v1`, initialized without a parent commit.
The legacy `main` ref remains unchanged at
`d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6` and is fetched as `origin/main`.
No legacy files are copied into the replacement. A later cutover must deliberately
handle the unrelated histories; merging this branch into `main` is not part of M00.

The four tenets are unchanged: installers receive the future packaged release,
idle infrastructure stays serverless, profiles remain bounded and explicit, and
the replacement has a single documented development workflow.

At the initial implementation stage, remote publication was blocked: GitHub's
connected integration returned HTTP 403 (`Resource not accessible by integration`)
on the initial Git tree creation request. Repository metadata reporting
`push: true` did not prove that the integration could write.

Continuation on 2026-09-13 verified the preserved branch remotely at
`725eb8bd67a080114df2c6062e0a2befe3176bc9` and a successful push
(`Everything up-to-date`). Its remote Quality workflow passed. The remote legacy
`main` hash is unchanged. This resolves publication access, not the M01 cloud
acceptance gate; the unrelated-history cutover remains unapproved.
