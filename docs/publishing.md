# Publishing the rebuild branch

The rebuild is an orphan branch named `rebuild/serverless-v1`. Legacy `main`
is unchanged. The initial integration write failed with HTTP 403; access is now
restored. On 2026-09-13, `git push origin rebuild/serverless-v1` succeeded with
`Everything up-to-date`. GitHub's branch API returned
`725eb8bd67a080114df2c6062e0a2befe3176bc9`, matching the preserved local tip.
The [Quality workflow](https://github.com/bholzer/blendfarm/actions/runs/34783501761)
passed for that revision. Remote `main` still points to
`d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.

Publish subsequent reviewed commits on this branch without rewriting any branch:

```sh
git push origin rebuild/serverless-v1
```

Do not force-push or replace `main`. The orphan branch has unrelated history;
decide how to cut over only after the implementation plan's acceptance gates.

## Restoring a saved bundle

The handoff archive contains both the source tree and a self-contained Git bundle.
Use the bundle to retain commits and the branch identity:

```sh
git clone --branch rebuild/serverless-v1 blendfarm-rebuild.bundle blendfarm
cd blendfarm
git remote set-url origin https://github.com/bholzer/blendfarm.git
npm ci
uv sync --locked
npm run check
```

Install the pinned runtimes first. Verify the bundle with `git bundle verify`
from an initialized repository when needed. The bundle contains no AWS credentials
or authenticated Git remote configuration.

Publishing code and passing local checks do not authorize a paid AWS test or
certify M01. Follow the bounded worker/network smoke guide and record actual
evidence before advancing to dependent application work.
