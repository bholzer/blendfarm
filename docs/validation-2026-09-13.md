# Local validation evidence

Date: 2026-09-13. Branch: `rebuild/serverless-v1`.

Exact tested revision: `339ebafbe99c878ac899100b4a86456862202478`.
The implementation is in parent commit
`9b2cc20dd203c849734b1e90ce14cd7a43b0153e`; the tested revision additionally formats
the worker README. Later handoff commits contain documentation only.

## Aggregate result

`npm run check` completed with exit code **0**. It ran the same aggregate command
configured in GitHub Actions. That workflow has not executed remotely because
GitHub integration writes returned HTTP 403.

| Layer                         | Passing cases |
| ----------------------------- | ------------: |
| Executable lint policy tests  |             4 |
| TypeScript shared contracts   |            67 |
| CDK infrastructure assertions |             5 |
| Python shared contracts       |            75 |
| Python worker behavior        |            46 |
| Python cloud-smoke behavior   |             8 |
| **Total**                     |       **205** |

The run also passed ESLint with zero warnings, Ruff, Prettier, Ruff formatting,
strict TypeScript, strict mypy across 35 source files, generated-contract drift
checks, and offline CloudFormation synthesis. Git whitespace checks passed.

The policy fixtures run the actual linters against deliberately excessive
branching/nesting and wide interfaces. Worker supervision tests launch local test
subprocesses; these exercise signals, timeouts, and separate protocol/log pipes.
They do not launch Blender.

## Environment and repeatability

- Actual local Node: 24.19.0; npm: 11.9.0; Python: 3.12.14.
- `.nvmrc` and CI pin Node 24.21.0. The actual local runtime is inside the declared
  `>=24.19.0 <25` engine range; execution on the exact CI patch remains unobserved.
- npm and uv lockfiles were installed successfully. The Python check commands use
  locked offline execution after installation.
- CDK alone skips upstream dependency declaration checking because its pinned
  declarations conflict with `exactOptionalPropertyTypes`; authored infrastructure
  source remains strictly checked.
- The environment emits an npm warning about its injected `http-proxy` setting;
  this is separate from repository lint results and did not fail the checks.

To repeat after installing the pinned toolchain:

```sh
npm ci
uv sync --locked
npm run check
```

The recovery archive includes the command log and synthesized smoke template in
addition to the source tree and Git bundle. The template is a candidate for the
reviewed smoke procedure, not a deployed stack or published installer.

## Independent review

Reviews are recorded in `docs/reviews`. Reported defects were fixed and rechecked:
quality-scope gaps, cross-language validation differences, malformed PNG
acceptance, animated settings overriding requested behavior, ZIP bounds,
cancellation/deadline coverage, numeric normalization, provider evidence, and
permanent AWS error classification. A final region check verified that both
worker clients honor the `AWS_REGION` supplied by Batch without requiring an
`AWS_DEFAULT_REGION` variable; it constructed clients without making AWS calls.

## Evidence not obtained

No AWS resources, real images, or real render outputs were created. No Blender
binary, Docker build, NVIDIA device, cold image pull, fresh-account installation,
cross-account ECR permission, deployed network, drain audit, upgrade, or restore
test was exercised. The image catalog remains empty. M01 and its live G01–G04/V20
gates remain open; M02–M08 are not implemented.
