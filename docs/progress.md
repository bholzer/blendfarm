# Rebuild progress

Updated: 2026-09-13 session; AWS receipts span 2026-09-13–14 UTC.
Branch: `rebuild/serverless-v1` (published orphan branch).

## Current milestone

**M00 is complete. M01 has a successful real cold worker/network baseline,
permission-failure recovery and scoped cleanup; the full milestone remains open.**
G03's no-enrollment distribution contract and release security/license clearance
are not established. The supported-image catalog remains empty. M02–M08 have
not started. This branch is not an installable release or a functioning web app.

This live continuation started at
`754e55c505d17b71b879903961d290a4cbcaaf2f`; the preceding locally tested runtime
revision was `732941a797ea760f5ce97ab115daacd17d650aa3`. Earlier implementation
and validation references remain in [validation evidence](validation-2026-09-13.md).

Live implementation and passing aggregate revision:
**`1bc09c449d66e9cbe5a492fc4073c8841acfe065`** (`npm run check`, 225 tests, exit 0).
The subsequent handoff corrections change documentation only.

## Work allocation and review

The previous foundation/runtime implementation is preserved. Live preparation
used disjoint publisher-preparation and observer-implementation ownership. Main
integrated the work, built/published candidates, operated AWS, reproduced/fixed
live defects, verified artifacts and performed exact-resource cleanup.

Independent publication/deployment boundary and native/system security reviews
preceded execution. Further independent reviews covered fixture portability,
failed cold evidence, retired-host identity, successful baseline evidence, V11
recovery, and cleanup boundaries. All reported blocking source/procedure findings
were resolved before advancing. See [preflight review](reviews/2026-09-13-live-preflight.md)
and [live worker/recovery review](reviews/2026-09-13-live-worker.md).

## Implemented and verified

- Official **Blender 4.5.13 LTS**, pinned amd64 Python/base/snapshot/build inputs,
  offline hash-locked wheels, nonroot UID/GID **10001**, no render-time package
  installation. The GPU image exposes the graphics capability required by OptiX.
- The pinned base now upgrades inherited packages before installing runtime
  libraries. This applied the available PCRE2 backport and removed six scan
  findings per image; it did not clear the remaining vulnerabilities.
- The read-only bounded observer preserves ephemeral ECS/ENI/host, pull, public-IP,
  claim, driver-report and drain evidence. Missing/failed evidence remains explicit;
  collection is not automatic milestone certification.
- Real cloud failure exposed save-time relative remapping of a factory brush path.
  The generator now preserves runtime-owned absolute paths. Local smoke relocates
  a copy through production `prepare_scene` in a fresh temporary workspace.
  It failed before the correction and passed afterward, including two runs in
  the same output directory. Production dependency validation was not weakened.
- Real GPU retirement exposed EC2's missing `VpcId` on a terminated host. The
  observer accepts only the exact ECS-bound terminated identity without that field;
  foreign/live identities still fail closed. Two regression cases failed before
  the fix; all 17 observer cases passed afterward. A real restarted observation
  confirmed drain without inventing historical AMI/public-address coverage.
- `npm run check` passed **225 tests**, ESLint/Ruff, formatting, strict TypeScript,
  strict mypy (**37 source files**), generated-contract drift and offline synthesis.
  The synthesized template hash remained the reviewed deployed hash. Runtimes:
  Node **24.21.0**, npm **11.9.0**, Python **3.12.14**, uv **0.12.11**.

The wire schema is unchanged. The worker remains M01 RENDER/PNG only: preflight,
EXR/preview/archive work, authentication, uploads/UI, durable application scheduling,
canonical commits, production recovery and installation releases are future work.

## Actual cloud outcomes

All work used `us-east-2`, installation `bf-smoke-20260913-5cb7714d`.
Publisher: **767828762160**, `uo-production-admin`, only the two exclusive ECR
repositories. Installation: **242089680953**, `uo-sandbox-admin`.

| Successful baseline | Actual backend    | Batch creation to start | ECS image pull |  Render |
| ------------------- | ----------------- | ----------------------: | -------------: | ------: |
| Utility retry       | CPU               |                55.148 s |       25.881 s | 1.472 s |
| CPU                 | CPU               |                49.282 s |       21.411 s | 0.752 s |
| GPU Spot            | OPTIX / NVIDIA L4 |               184.742 s |       12.241 s | 2.443 s |

Each produced one versioned, checksum-verified, fully decoded **320 × 180 PNG**
at eight samples; Main visually inspected actual outputs. These tiny-scene
observations are not throughput guarantees. Exact job, source, claim, execution,
artifact and image identities are recorded in the live review and raw evidence.

GPU host: **g6.xlarge Spot**, **ami-0330691dbc11ff3d6**, encrypted **120 GiB gp3**
root volume. ECS reported NVIDIA driver **580.159.03**; there was no direct
`nvidia-smi` probe. Metadata options requested tokens/hop limit 1 but remained
`pending`; direct metadata-endpoint enforcement was not verified.

Historical corrected regional digests, now deleted with the test repositories:

- CPU/utility: `sha256:b7f9ba161559a3113a3046346ad804a3b24a5ac4b9a5714699eb9f4aa2ea070d`
- GPU: `sha256:033f756137152abf5c293ec5de71311ecf1abdda0f18a18cbe43e14e83036de1`

These are evidence identities, not currently pullable release artifacts.

There were **eight physical jobs**, each with one Batch attempt: the original
`INVALID_SCENE` utility failure; its separately approved successful retry; CPU;
GPU Spot; separate S3, ECR and logging permission failures; and successful restored
utility execution. Source denial returned **INCOMPATIBLE_RUNTIME / 31** with no
frames. ECR and logging denials failed startup with explicit provider diagnoses,
no claims and no attempt objects. Both roles were restored before recovery.
No automatic Batch resubmission, GPU On-Demand fallback, quota increase or
region/type expansion occurred. Provider-internal initialization retries remain
visible in raw reasons.

Public IPv4, no-ingress worker rules, TLS egress, public routes, S3/DynamoDB gateway
endpoints, and absence of NAT/paid interface endpoints were observed. All jobs
settled and physically drained. GPU drain is bounded across a preserved observer
gap, not given a fabricated exact duration. Original incomplete/error-bound and
restarted incomplete-but-drained sessions remain separate.

## Cleanup and remaining inventory

Scoped cleanup was verified by **2026-09-14 01:40:16Z**:

- Dedicated `blendfarm-network-smoke` stack: **DELETE_COMPLETE**, active name absent.
- Exact retained bucket: all **30 versions** preserved and removed, no delete
  markers or multipart uploads, then bucket deleted. The **8-item** coordination
  table and **7-stream** log group were preserved and deleted.
- Both publisher repositories, `blendfarm-smoke-cpu` and `blendfarm-smoke-gpu`,
  deleted with all **four** original/corrected image revisions, after fresh
  account/ARN/creation-time/tag/policy/full-image-inventory guards. Each exact
  post-delete describe returned **RepositoryNotFoundException**.
- Exact VPC, ENIs, subnets, routes, endpoints, security groups, NAT inventory,
  queues, compute environments, Auto Scaling group, launch templates, IAM roles
  and instance profile are absent. The GPU host is terminated; its exact ENI and
  EBS volume return typed NotFound. No manual host/ENI/EBS deletion was needed.
- Historical Batch jobs, three inactive definition revisions and three inactive
  ECS clusters remain visible. The synchronous one-shot `instant` fleet record
  `fleet-0bb777b7-64a4-66a7-2c12-2baa3b59a1cb` remains provider-labelled `active`,
  referencing only the terminated host. It does not maintain capacity; its Auto
  Scaling group and launch templates are gone. It was intentionally not manually
  deleted. This is not a claim of an empty account.
- Account service-linked roles and existing environments were not deleted.
  The **$10 + $2** planning contingencies were not AWS-enforced caps; finalized
  billing is unverified. No active/billable resource in the specified test scope
  was found in the final inventories.

Raw receipts, separate observer sessions, full reviews and preserved object/log/
coordination/image metadata remain in ignored `build/smoke/live-20260913/` and
`build/smoke/publisher/`. Exact final inventory: `cleanup-result.json`; retained
content index: `retained-data/preservation.json`. Local OCI layouts/candidate tags,
inputs and real render evidence remain under `build/runtime-inputs/`; the owned
BuildKit builder and temporary registry credential directory were removed.
Unrelated local workloads were untouched.

## Remaining external gate and next step

1. **G03 is still open.** The separately authorized accounts proved authenticated
   cross-account pulls, but their policy individually enrolled the sandbox account.
   No broader no-enrollment publisher policy or release publication is authorized.
2. **Release clearance is still open.** Corrected scans retain **34 findings per
   image**, including **four critical**. Independent security acceptance was only
   for the trusted factory fixture, not production/untrusted scenes or licenses.
3. Keep the supported catalog empty. Do not reuse deleted ECR references as
   runnable parameters, mark full M01 complete, or begin M02 prematurely. Any new
   paid execution/publication needs its own bounded authorization.

**Paused after this phase at the user's request.** No further deployment,
publication of release artifacts, or next-milestone work will begin automatically.
When resumed, the next gate is no-enrollment distribution and release clearance;
expanded publisher/paid-test authorization is still required. GitHub and the two
AWS profiles are no longer access blockers. Legacy `main` remains intact.
