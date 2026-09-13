# Publishing the rebuild branch

The local rebuild is an orphan branch named `rebuild/serverless-v1`. Legacy `main`
is unchanged. GitHub rejected the initial write with HTTP 403, so there is no
verified remote rebuild branch or remote CI run from this session.

Once the repository connection has write access, publish this branch without
rewriting any existing branch:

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
