# Blender worker: M01 implementation

The worker implements the S3/DynamoDB/Blender path. Local linux/amd64 CPU and GPU
candidate images build, and real CPU fixtures render with networking disabled as
UID/GID 10001. The authorized AWS continuation completed cold utility/CPU and
NVIDIA L4 OptiX renders, validated versioned outputs and claims, exercised separate
S3/ECR/logging denials and recovery, and observed physical drain. The first cloud
fixture failure and subsequent generator/relocation correction remain documented,
not hidden. See [progress](../../docs/progress.md) and the
[live review](../../docs/reviews/2026-09-13-live-worker.md). The release catalog
stays empty until the remaining M01 gates pass.

## Container contract

Entrypoint: `python -m workers.blender`. Batch overrides only the four pointer
arguments; it must not repeat the entrypoint:

```sh
python -m workers.blender \
  --manifest-bucket "$MANIFEST_BUCKET" --manifest-key "$MANIFEST_KEY" \
  --manifest-version "$MANIFEST_VERSION" --manifest-sha256 "$MANIFEST_SHA256"
```

| Environment                 | Meaning                                                                                     |
| --------------------------- | ------------------------------------------------------------------------------------------- |
| `BF_COORDINATION_TABLE`     | Precreated attempt-coordination table; legacy alias `BLENDFARM_COORDINATION_TABLE` accepted |
| `BLENDFARM_INSTALLATION_ID` | Required installation identity pinned by the job definition                                 |
| `AWS_BATCH_JOB_ID`          | Physical Batch job ID supplied by AWS                                                       |
| `AWS_REGION`                | Regional SDK target supplied by the job definition                                          |
| `BF_SCRATCH_ROOT`           | Writable task-local root; default `/scratch`                                                |
| `BLENDER_BIN`               | Image-owned exact binary; default `/opt/blender/blender`                                    |

Pointer arguments can alternatively use `BLENDFARM_MANIFEST_BUCKET`,
`BLENDFARM_MANIFEST_KEY`, `BLENDFARM_MANIFEST_VERSION_ID`, and
`BLENDFARM_MANIFEST_SHA256`. No secrets or credentials are passed in the request.
SDK credentials come from the Batch job role.

Requests load from `installations/<installationId>/control/` and sources from
`installations/<installationId>/inputs/` in the same versioned bucket. Every
request/source read specifies `VersionId` and verifies the whole-file SHA-256.
Multipart ETags and composite checksums are not treated as whole-file SHA-256.

Coordination keys match the shared plan: `PK=I#<installationId>#RUN#<runId>`,
`SK=TASK#<taskId>#ATTEMPT#<attempt>`. The control plane precreates an eligible,
unrevoked record with the frozen config digest. An atomic conditional update
sets the physical winner and execution ID **before scene download**. An ambiguous
claim response can reconnect only with the same physical and wrapper execution
IDs. No stale-heartbeat claim stealing occurs. A duplicate exits with code 10
without downloading a scene or publishing outputs.

## Execution and output

Startup probes the actual Blender version and device before downloading the
scene. CPU never invokes Cycles GPU preferences. GPU policies are `OPTIX` or
`OPTIX_WITH_CUDA_FALLBACK`; neither permits CPU. The trusted driver opens the
scene with scripts disabled and applies frozen settings after opening **and after
every frame evaluation**, because animated Cycles settings can otherwise restore
CPU selection or old samples. The runtime probe is a separate small process;
one scene-loading Blender process serves the task's whole frame chunk.

The exact release check uses `bpy.app.version`, not the human-readable banner
(which includes ` LTS`). Scene dependencies must exist beneath the resolved source
root or Blender's image-owned system `DATAFILES` directory. The latter contains
factory brush assets referenced by ordinary packed scenes; it is not permission
to use arbitrary host files. Symlinks resolving outside both roots still fail.
The nonroot container uses `/scratch` as its writable home/cache root.

Blender runs in a process group with background mode, factory defaults, disabled
auto-execution and explicit Python-failure exit code. The wrapper sends one frame
permission at a time after a synchronous claim check. A dedicated inherited pipe
carries driver events; ordinary Blender stdout is structured diagnostic log data.
Each output is independently checked as a PNG, with exact effective dimensions,
chunk integrity and successful pixel decoding before any publication.

Artifacts publish first at:

```text
installations/<id>/attempts/<run>/<task>/<attempt>/<batchJobId>/frames/<frame:06d>/image.png
```

The frame manifest publishes last at `.../manifests/frame-<frame>.json` (unpadded
frame number). `task-summary.json` references exact frame-manifest versions and
records the actual backend/devices. All publication requires a non-null S3 version
ID. Canonical completion still belongs to the future event reducer; worker exit
status or an S3 prefix listing is not proof of accepted frames.

A heartbeat thread remains responsive during rendering and updates every 60
seconds. Revocation blocks the next frame and stops the supervised child. SIGTERM
and SIGINT set cancellation; the wrapper terminates the process group, waits up
to five seconds, and kills it if necessary. Completed, already published frames
remain available for canonical settlement. There is no promise to salvage an
unpublished current frame during termination or checkpoint a partial render.

Deadline and scratch checks run during Blender supervision, source transfer,
ZIP extraction, artifact hashing and streaming upload-body reads. Individual AWS
socket waits and the small terminal summary have bounded SDK timeouts/retries;
process cleanup has its own bounded grace period. A timeout maps to
`RESOURCE_EXHAUSTED`, preserving that runtime limits are explicit.

## Current bounds

M01 supports packed `.blend` or ZIP source and PNG rendering. ZIPs allow only
stored/deflated ordinary files/directories; paths cannot traverse, be absolute,
use backslashes, collide case-insensitively, or introduce links/special files.
Bounds: 20 GiB source, 40 GiB maximum expanded source (also constrained by the
request), 20,000 entries, depth 32, 1,024 UTF-8 path bytes, 255 bytes per component,
and maximum compression ratio 200. Disk usage checks preserve 256 MiB of physical
free-space reserve in addition to the configured task budget. Output decoding is
limited to 64 million pixels. These bounds can reject unusually compressible or
large valid scenes; raising them requires evidence and matching resource limits.

Compositor File Output nodes, multiview output, missing/external dependencies,
EXR, previews, INSPECT and ARCHIVE tasks remain unsupported here. They belong to
later milestones and must not be advertised by a release until implemented and
validated. Trusted-owner scenes remain the security boundary; disabling script
auto-run is not a hostile-scene sandbox.

| Exit | Outcome               |
| ---- | --------------------- |
| 0    | SUCCESS               |
| 10   | DUPLICATE_EXECUTION   |
| 20   | CANCELLED             |
| 30   | INVALID_SCENE         |
| 31   | INCOMPATIBLE_RUNTIME  |
| 32   | RESOURCE_EXHAUSTED    |
| 40   | TRANSIENT_IO          |
| 50   | RENDER_FAILED         |
| 70   | INTERNAL_WORKER_ERROR |

Missing exact S3 keys/versions are deterministic input failures. Access denial,
missing installation resources or credentials, and incompatible image/device
selection are configuration failures. Throttling and transport interruptions are
transient. Safe AWS error codes are preserved without logging raw service messages.

## Developer verification

Run the focused code checks with the root locked environment:

```sh
uv run pytest workers/blender/tests
uv run ruff check workers/blender fixtures/scenes
uv run mypy workers/blender
```

The tests exercise exact-version reads, checksum failures, source limits,
conditional claim identity, duplicate exit before scene download, revocation,
CPU isolation, explicit GPU fallback, overrides after frame evaluation, ZIP
bounds, decoding a deliberately malformed PNG, publication order, guarded
streaming, normalized numeric wire identities, and real fake-process event pipes
and termination. They do not emulate AWS Batch networking or Blender rendering.

After obtaining the reviewed exact Blender candidate, run a real local fixture:

```sh
uv run python -m workers.blender.smoke \
  --blender-bin "$BLENDER_BIN" --blender-version "$BLENDER_VERSION" \
  --device-policy CPU --output /tmp/blendfarm-cpu-smoke
```

The smoke retains `sample.blend`, renders a copied/relocated source through the
production preparation helper, then removes its temporary workspace after Blender
exits. Reusing the same output directory is supported. Check command success:
previous output/report files can remain after a failed run.

Repeat for `OPTIX` on the candidate NVIDIA host. The local report labels its scope
`LOCAL_BLENDER_ONLY`. Follow `images/README.md` for digest-pinned build inputs and
the infrastructure M01 procedure for uncached AWS CPU/GPU, logs, public-IP and
routing, drain, cancellation, disk packing, and teardown evidence.
