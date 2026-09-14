# Validation evidence

Date: 2026-09-13. Branch: `rebuild/serverless-v1`.

Exact tested revision: `339ebafbe99c878ac899100b4a86456862202478`.
The implementation is in parent commit
`9b2cc20dd203c849734b1e90ce14cd7a43b0153e`; the tested revision additionally formats
the worker README. Later handoff commits contain documentation only.

The sections below through "Evidence not obtained" describe the original stage.
The [continuation](#continuation-local-runtime-and-aws-readiness) records the
subsequent real local builds/renders and restored AWS/GitHub access separately.
The [authorized live continuation](#authorized-live-continuation) records the
later real AWS executions and cleanup. Earlier no-cloud statements are historical
stage snapshots, not the current milestone state.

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

## Continuation: local runtime and AWS readiness

Date: 2026-09-13. Tested implementation revision:
**`732941a797ea760f5ce97ab115daacd17d650aa3`**. Subsequent handoff edits are
documentation only. The preserved starting branch was
`725eb8bd67a080114df2c6062e0a2befe3176bc9`.

### Aggregate and review

`npm run check` exited **0** after the integration fixes. Exact runtimes:
Node **24.21.0**, npm **11.9.0**, Python **3.12.14**, uv **0.12.11**.
Node's official Darwin arm64 archive SHA-256 was verified before extraction;
locked npm/uv dependencies installed without changing lockfiles.

| Layer                         | Passing cases |
| ----------------------------- | ------------: |
| Executable lint policy        |             4 |
| TypeScript shared contracts   |            67 |
| CDK infrastructure assertions |             5 |
| Python shared contracts       |            75 |
| Python worker behavior        |            49 |
| Python cloud-smoke behavior   |             8 |
| **Total**                     |       **208** |

ESLint/Ruff, Prettier/Ruff formatting, strict TypeScript, strict mypy across
35 source files, generated-contract drift, and offline synthesis also passed.
The full local log is `build/aggregate-check.log`. Two numeric-runtime regressions
were exercised during the failure/fix cycle; all nine focused device/scene tests
passed after the fixes.

Two implementation agents and two independent reviewers completed this stage,
with independent rechecks after fixes. See
[review findings](reviews/2026-09-13-runtime-readiness.md) and
[runtime decision](decisions/0005-real-runtime-candidate.md).

### Actual image and Blender execution

Docker **28.5.2**, OrbStack Linux arm64 host, **linux/amd64 execution**. This is
local emulation, not native AWS x86 hardware or NVIDIA execution. The isolated
digest-pinned BuildKit builder was removed after use; unrelated containers and
builders were not changed.

Selected Blender **4.5.13 LTS**, official archive **378033952 bytes**, SHA-256
`da4e69b06b75b9e642d106496c50e7e240218b411d2f6e18271c1d1d819cef91`.
All 14 locked Linux/CPython 3.12 wheels were downloaded and hash-verified.
Exact upstream/base/snapshot/frontend/builder provenance and build commands are
in [image preparation](../workers/blender/images/README.md) and
`build/runtime-inputs/candidate.json`.

The runtime base and both workers built. Worker RUN instructions had networking
disabled and installed only local hash-locked wheels. These are **local OCI
manifest digests, not published regional ECR objects**:

| Image | OCI manifest SHA-256                                               | Referenced stored bytes |
| ----- | ------------------------------------------------------------------ | ----------------------: |
| Base  | `f4aadbeb56ed01ef637175e4dbaf35bbc209f80d5429f49441934d021335fff7` |               126352110 |
| CPU   | `8bcc51a63b42d354073bcf57dfcd6326e4295364ef046ca8eca1c575175ba00e` |              1046037557 |
| GPU   | `4f0730ee992d396af30d989d2e0f9029c83546e408eef1d271500a7250c1dc1c` |              1046037833 |

Every referenced manifest/config/layer blob was checked for existence, exact
descriptor byte length and SHA-256: seven base blobs and sixteen per worker.
Loaded Docker configuration IDs matched the corresponding OCI configurations,
linux/amd64 architecture, UID/GID **10001:10001**, variant, and `HOME=/scratch`.
Each loaded image reports **1973295611 bytes**; stored/compressed descriptor
bytes and loaded image size are different measurements.

Seventeen worker/contract runtime Python files in the CPU image match the checked
checkout byte-for-byte. The copied build helper predates its final Ruff formatting,
and image documentation predates final handoff text; neither is worker execution
code. This is not a claim of bit-identical rebuilding from every final doc byte.
Source hashes, OCI layouts, metadata, OS package inventory and CLI help/version
are retained under `build/runtime-inputs/`.

The exact real fixture command used the CPU image, `--network none`, four CPUs,
8 GiB memory, default image UID/GID, read-only fixture mounts, and a writable
evidence mount:

```sh
docker run --rm --platform linux/amd64 --network none --cpus 4 --memory 8g \
  --mount "type=bind,src=$PWD/fixtures,dst=/app/fixtures,readonly" \
  --mount "type=bind,src=$PWD/packages/contracts/fixtures,dst=/app/packages/contracts/fixtures,readonly" \
  --mount "type=bind,src=$PWD/build/runtime-inputs/local-cpu-final,dst=/scratch/evidence" \
  --entrypoint python blendfarm-candidate:4.5.13-cpu \
  -m workers.blender.smoke --blender-bin /opt/blender/blender \
  --blender-version 4.5.13 --device-policy CPU --output /scratch/evidence
```

Exit **0**. The generated packed scene's saved 96×96, 50%, four-sample values
were overridden: **frame 1, 320×180, 100%, eight samples, PNG, CPU backend**.
Driver-reported render duration: **2.061412742943503 seconds**. PNG decoded and
was visually inspected; SHA-256:
`4cc1f39d1701b9ade892e9d7124a5c76d598e1200c92caccf65a28ec8b29f5d3`.
The report, output, scene and command log are in
`build/runtime-inputs/local-cpu-final/`. This timing excludes AWS startup,
download, upload and drain, and is not a GPU/production performance estimate.

Actual binary help exposed the required CLI flags. Real driver probes verified:

- Exact 4.5.13 CPU: `RUNTIME_READY`, actual CPU backend.
- Requested 4.5.12 against 4.5.13: `INCOMPATIBLE_RUNTIME` / code 31.
- GPU image with OPTIX and OPTIX_WITH_CUDA_FALLBACK on this GPU-less host:
  both `INCOMPATIBLE_RUNTIME` / code 31, no CPU fallback, no frames.
- All probes ran UID/GID 10001 with writable scratch/home and networking disabled.

The initial real runs reproduced the LTS display-version rejection, invalid OCI
index, bundled factory-asset rejection, and nonroot home warning. Corrected
execution passed; no input-specific asset filename exception was added.

### Read-only cloud and publication evidence

The preserved branch push succeeded; GitHub returned the expected remote tip.
[Remote Quality run 34783501761](https://github.com/bholzer/blendfarm/actions/runs/34783501761)
passed for `725eb8bd`. Remote `main` remains
`d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.

`AWS_PROFILE=uo-sandbox-admin` authenticated in `us-east-2`. Thirty recorded
read-only AWS CLI calls obtained AMI, quotas, narrow resource existence/usage
and regional price evidence. The selected candidate is
`ami-0330691dbc11ff3d6`, Amazon x86 ECS AL2023 GPU, `/dev/xvda`, with published
NVIDIA **580.159.03** metadata; proposed instance **g6.xlarge**.
Observed quotas: **140** Fargate On-Demand vCPUs, **8** G/VT Spot vCPUs,
**0** G/VT On-Demand vCPUs. Offerings are not capacity guarantees.
The exact proposed stack and two smoke ECR repositories were absent.

The synthesized template SHA-256 is
`7934f6382b568f9f1baa515f8fb8fff5a2dab9a31d749382f7b400a797315938`.
Readiness commands/raw results/prices are in `build/smoke/readiness/`;
the concrete unapproved scope is `build/smoke/authorization-request.json`.
No complete CloudFormation parameters or regional worker digests were fabricated.

The V11 restoration procedure was exercised only as a throwaway local shell
scenario with fake AWS functions: failing inventory (exit 42) and absent summary
(exit 5) occurred after restoration; a nonterminal provider result stopped
(exit 1) without removing denial. `build/smoke/local-v11-restoration.json`
records these observations. They do not prove live IAM propagation or AWS recovery.

### Inventory and remaining gate

**No AWS mutation, ECR publication, resource launch, quota request or deletion
occurred.** Local candidate tags/OCI layouts, downloaded inputs, evidence, Node/uv
tooling, `.venv` and npm dependencies remain for the next session. The owned
`blendfarm-runtime-local` builder was removed and its container inventory is
empty. Ephemeral render/probe containers used `--rm`; no smoke service remains.

Next: obtain explicit authorization for candidate ECR publication, the sequential
utility/CPU/GPU Spot baseline (**$10 planning contingency**), separately scoped
V11 utility failures/recovery (**$2**), and exact-resource cleanup including
retained versions/table/logs/exclusive repositories. These are not enforced dollar
caps. G03 additionally needs a separately authorized publisher/install account
pair; one-account pulls cannot prove it.

Real NVIDIA/AMI compatibility, regional image pulls, AWS claims/logs/S3/network,
cold startup, permission-removal behavior, V20 drain, cross-account distribution,
and vulnerability/license clearance remain unverified. The supported catalog
stays empty and M02–M08 remain unstarted.

## Authorized live continuation

Session date: 2026-09-13; provider timestamps span 2026-09-13–14 UTC.
Starting branch revision: `754e55c505d17b71b879903961d290a4cbcaaf2f`.
This stage is a trusted-candidate smoke, not a release or full M01 certification.

### Local checks and real regressions

The completed `npm run format && npm run check` aggregate returned **0**:

| Layer                              | Passing cases |
| ---------------------------------- | ------------: |
| Executable lint policy             |             4 |
| TypeScript shared contracts        |            67 |
| CDK infrastructure assertions      |             5 |
| Python contracts, worker and smoke |           149 |
| **Total**                          |       **225** |

ESLint/Ruff, both format checks, strict TypeScript, strict mypy (37 source files),
generated-contract drift and offline infrastructure synthesis also passed.
`build/aggregate-live-check.log` preserves this command output. The synthesized
template SHA-256 remained identical to the reviewed deployed template.

Final committed aggregate: **`1bc09c449d66e9cbe5a492fc4073c8841acfe065`**,
`npm run check` returned **0**, with the same **225 tests** and all gates, in
13.79 seconds. Output: `build/aggregate-live-final-check.log`; machine-readable
record: `build/smoke/live-20260913/final-quality-check.json`. Subsequent handoff
corrections are documentation-only.

Real Blender verification covered save-time factory-asset relocation failure,
the corrected generator, production `prepare_scene`, and two successful repeated
local CPU runs in the same output directory. The immutable cloud production
runtime stayed unchanged; the embedded developer smoke helper is older than the
corrected local helper. Observer host-retirement regression: **2 failed / 2 passed
before**, all **17 observation tests passed after**; the corrected CLI then ran
against the actual terminated AWS host and observed drain without falsely
crediting missing historical fields.

### Live worker, permission and drain evidence

The [live review](reviews/2026-09-13-live-worker.md) records exact physical job IDs,
source identity, timing observations, independent review scopes and limitations.
The corrected CPU/utility image was
`sha256:b7f9ba161559a3113a3046346ad804a3b24a5ac4b9a5714699eb9f4aa2ea070d`;
GPU was `sha256:033f756137152abf5c293ec5de71311ecf1abdda0f18a18cbe43e14e83036de1`.
These regional manifests were independently read and rehashed before cleanup.
They are no longer pullable from the deleted test repositories.

Successful utility/CPU/GPU Spot baselines produced one actual 320 × 180 PNG each,
at eight samples, with matching immutable input/output versions, checksums,
decoded pixels, request/configuration and winning claim/execution identity.
Main visually inspected the actual AWS frames. GPU used OptiX/NVIDIA L4 on
g6.xlarge, pinned AMI `ami-0330691dbc11ff3d6`, encrypted 120 GiB gp3 root.
ECS reported driver 580.159.03; direct `nvidia-smi` and metadata-endpoint
enforcement were not tested.

Exactly **eight** physical jobs ran, including the retained original
INVALID_SCENE utility failure and its separately authorized retry. Each had one
Batch attempt. Separate S3/ECR/CloudWatch denials produced the expected actionable
failure with no successful frame; both affected roles were restored before the
final successful utility recovery. No automatic Batch replacement, On-Demand
GPU fallback, quota increase or type/region expansion occurred. Provider-internal
initialization retries are not hidden.

All eight executions settled and physical capacity drained. Utility/CPU startup,
image-pull and render durations are separate measurements, not performance
guarantees. Original GPU observer errors and the observation gap remain visible;
its later drain time is bounded, not invented. Negative-startup observers
correctly lack worker claim/pull evidence, while the final recovered utility
has a complete, zero-error 88-snapshot session.

### Cleanup and preserved evidence

By **2026-09-14 01:40:16Z**, the exact dedicated stack was DELETE_COMPLETE and its
active name was absent. All **30 S3 object versions** (3,716,548 bytes), **8
coordination items**, **7 complete log streams**, and **4 regional image
revisions' manifests/scans** were preserved before the authorized retained
bucket/table/log-group and two publisher repositories were deleted.

CloudFormation removed reserved stack tags from the retained S3 bucket.
Cleanup paused and reconciled its immutable stack DELETE_SKIPPED binding,
unchanged installation/purpose tags and all 30 unchanged version IDs/lengths.
No namesake was adopted. Table ARN/creation/items and log-stream names/creation
times also matched; final log cursors showed no data added since preservation.

Typed absence and exact empty inventories cover the retained data resources,
VPC/network, queues/compute environments, Auto Scaling group, both launch
templates, roles/profile and exact GPU ENI/EBS. The host was already terminated;
no manual host/ENI/EBS deletion was needed. Both exact publisher describes return
RepositoryNotFoundException after fresh identity/creation/tag/policy/all-revision
guards. Raw proof: `build/smoke/live-20260913/cleanup-result.json` and numbered
receipts; full retained data: `retained-data/`.

Historical Batch jobs, inactive definition revisions/ECS clusters and the
terminated host remain visible. The `instant` fleet record
`fleet-0bb777b7-64a4-66a7-2c12-2baa3b59a1cb` is still labelled active but references
only that terminated host; its Auto Scaling group and templates are absent.
AWS defines `instant` as a
[synchronous one-time request](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-fleet-request-type.html),
not capacity maintenance. It was left unchanged. Existing environments and
account service-linked roles were not deleted; no empty-account claim is made.

### Remaining gate

G03 no-enrollment distribution is not proved by individually allowing this
sandbox account. Corrected scans retain **34 findings per image, four critical**;
trusted-fixture acceptance is not production/untrusted-scene or license clearance.
Final billing is unverified, and the $10 + $2 contingencies were not hard caps.
The supported catalog remains empty; M01 remains open and M02–M08 unstarted.
