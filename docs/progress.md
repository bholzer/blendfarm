# Rebuild progress

Updated: 2026-09-13. Branch: `rebuild/serverless-v1` (published orphan branch).

## Current milestone

**M00 is complete. M01 now has real local candidate builds and a successful CPU
render; its live AWS acceptance gate remains open.** M02–M08 have not started.
The branch is not an installable release or a functioning web application.

Tested continuation implementation revision:
**`732941a797ea760f5ce97ab115daacd17d650aa3`**. Later handoff changes are
documentation only. The preserved starting tip was
`725eb8bd67a080114df2c6062e0a2befe3176bc9`; original implementation and validation
revisions remain recorded in [validation evidence](validation-2026-09-13.md).

## Work allocation and independent review

The earlier four implementation streams and two independent review streams are
preserved. This continuation used disjoint ownership:

| Workstream      | Owned paths                                                                | Delivery                                                                                                                |
| --------------- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| RuntimeInputs   | `workers/blender/images`                                                   | Verified official release/base/snapshot/wheels, local OCI build route, numeric build-version check                      |
| AwsReadiness    | `tools/smoke`, `docs/network-smoke.md`                                     | Read-only AMI/quota/price/resource evidence and bounded authorization/V11/cleanup procedure; no tooling framework added |
| Orchestrator    | Integration, driver/regressions, decisions/progress/validation/publication | Real builds/render/probes, defect reproduction/fixes, aggregate checks and handoff                                      |
| RuntimeReview   | Read-only image/runtime review                                             | Independent review plus rechecks after integration fixes                                                                |
| ReadinessReview | Read-only AWS procedure review                                             | Independent cost/safety review plus restoration recheck                                                                 |

All reported blocking findings were resolved before advancement. The real run
also exposed a bundled factory-asset dependency rejected by the source-only
boundary and an unwritable nonroot home. Both were fixed and independently
rechecked. See [continuation review](reviews/2026-09-13-runtime-readiness.md).

## Implemented and verified

- Verified **Blender 4.5.13 LTS** Linux x64 archive and 14 locked CPython 3.12
  wheels; pinned Python amd64 manifest, Debian snapshot, frontend and builder.
- Built local base, CPU and GPU candidate images without AWS publication.
  Corrected Docker/OCI exporter ordering; complete descriptor hash/size closure
  and loaded configuration identities pass for both worker variants.
- Real CPU fixture: **320×180 PNG, 100%, eight samples, CPU backend**, UID/GID
  **10001**, four CPUs/8 GiB, networking disabled. Output decoded and visually
  inspected. Driver render time **2.0614 seconds**, not an AWS startup benchmark.
- Actual numeric-release mismatch and both unavailable GPU policies reject with
  **INCOMPATIBLE_RUNTIME / 31**, without CPU fallback or output frames.
- `npm run check` passed **208 tests**, ESLint/Ruff, formatting, strict TypeScript,
  strict mypy (35 source files), generated-contract drift and offline synthesis.
  Exact pinned Node **24.21.0**, npm **11.9.0**, Python **3.12.14**, uv **0.12.11**.
- V11 post-terminal restoration now precedes fallible diagnostics and final
  recovery checks both roles. Local fake-AWS shell scenarios verify ordering only;
  no real permission injection or IAM propagation evidence is claimed.

Existing exact-version/checksum S3 I/O, conditional claims, explicit device
policy, supervision, immutable publication and bounded cloud-smoke behavior remain.
The shared wire schema is unchanged. Decision 0005 records the numeric runtime
identity, image-owned bundled-asset boundary and local OCI candidate path.

The worker remains M01 RENDER/PNG only. Preflight, EXR/preview/archive work,
authentication, uploads/UI, durable application scheduling, canonical frame
commits, production recovery and installation releases remain future milestones.
The supported-image catalog is deliberately empty.

## External state and resource inventory

- GitHub write access is restored. The preserved branch push succeeded, and its
  [remote Quality run](https://github.com/bholzer/blendfarm/actions/runs/34783501761)
  passed. Legacy `main` remains `d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.
- `AWS_PROFILE=uo-sandbox-admin` authenticates in **us-east-2**. Recorded read-only
  checks found Fargate On-Demand quota **140 vCPUs**, GPU Spot **8**, GPU On-Demand
  **0**. No quota increase or fallback is authorized.
- Candidate GPU: **g6.xlarge**, **ami-0330691dbc11ff3d6**, Amazon ECS AL2023 x86,
  `/dev/xvda`; published driver **580.159.03** is metadata, not runtime proof.
- The exact proposed stack `blendfarm-network-smoke` and repositories
  `blendfarm-smoke-cpu`/`blendfarm-smoke-gpu` were absent. **No AWS resources were
  created, modified or deleted; no ECR push occurred.**
- The owned local `blendfarm-runtime-local` builder was removed; smoke/probe
  containers used `--rm`. Unrelated Docker workloads were untouched. Candidate
  tags/OCI layouts, inputs and evidence remain under `build/runtime-inputs/`;
  readiness/approval records remain under `build/smoke/`. Local pinned tooling,
  `.venv` and npm dependencies remain available. No local smoke service remains.

## Next external gate

The concrete pending scope is in `build/smoke/authorization-request.json`, with
installation ID `bf-smoke-20260913-5cb7714d`, exact local candidate evidence and
reviewed template checksum. See [the runbook](network-smoke.md) for commands and
cost assumptions. No runnable CloudFormation parameter file exists until actual
regional ECR digests are obtained after an authorized push.

Required user involvement:

1. Authorize creation of the two exclusive candidate ECR repositories/publication,
   the dedicated no-NAT stack and three sequential utility/CPU/GPU Spot jobs:
   **$10 planning contingency**, no On-Demand fallback or quota/type/region expansion.
2. Separately authorize three V11 utility failures plus one recovery job: **$2**.
3. Authorize scoped stop/cleanup and, after preserving evidence, deletion of the
   exact test-owned retained bucket versions/uploads, table, log group and two
   exclusive repositories within 24 hours. Existing environments and account
   service-linked roles remain untouched. These amounts are not hard AWS caps.
4. Supply/authorize a separate publisher/install-account pair for **G03**;
   this single account cannot prove fresh-account image distribution.

After approval: publish exact regional images, refresh mutable readiness inputs,
review/execute the dedicated change set, run the bounded cold tests, collect real
output/claim/log/public-IP/pull/drain evidence, and resolve failures before marking
M01 complete or starting M02. GPU/AMI compatibility, cloud consistency/IAM,
cross-account pulls, V20 drain, actual cost and vulnerability/license clearance
remain unverified. No architecture restart is needed.
