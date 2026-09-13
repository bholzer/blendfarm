# Shared contracts

The JSON Schemas in `schemas/` are the canonical M00/M01 wire contracts. TypeScript types are generated from them; Python loads the same files with `jsonschema`. Neither validator fetches schemas over the network. The HTTPS schema identifiers are stable names, not runtime dependencies.

Run `npm run generate -w @blendfarm/contracts` after schema changes. `npm run check:generated -w @blendfarm/contracts` fails when checked-in types drift. `npm test -w @blendfarm/contracts` and `uv run pytest workers/contracts/tests` exercise the same valid/invalid fixture corpus and canonical configuration digest.

The implemented document kinds are `render-task-request`, `render-configuration`, `frame-manifest`, `task-summary`, and `error-envelope`. INSPECT, ARCHIVE, application records, and the complete HTTP API belong to later milestones. A supported schema does not certify a particular Blender image or GPU host.

## Immutable pointers and digests

An S3 pointer requires `bucket`, `key`, a nonempty `versionId` other than `null`, and lowercase whole-file SHA-256 hex in `sha256`. `bytes` is optional for source and manifest pointers and mandatory for frame artifacts. Multipart composite checksums and ETags are not whole-file digests. The worker must read the exact version and independently verify its bytes.

`configDigest` uses `sha256:<64 lowercase hex digits>`. `configurationDigest` / `configuration_digest` validate the full configuration and hash compact UTF-8 JSON with ASCII property keys sorted lexicographically. Integral numeric values are serialized without a decimal fraction, including negative zero as `0`. Floats with fractional values, nonfinite numbers, and integers outside JavaScript's safe range are rejected. No newline is hashed. The fixture records the exact canonical string and expected digest for both languages.

The configuration includes source identity, scene, frames, exact Blender version, image digest, architecture, render settings, and device policy. Queue, purchase model, retention, concurrency, timeout, and attempt number are excluded and belong to execution policy. The catalog must bind an image digest to its driver/adapter compatibility before release. These validators do not authenticate provenance or compare a submitted request with its stored canonical configuration.

## Initial bounds

These are explicit application envelopes for the first wire version, not measured Blender or AWS limits: positive frames through 1,000,000, at most 10,000 unique frames per request, dimensions through 16,384, samples through 4,096, runtime from 60 seconds through 72 hours, scratch from 1 MiB through 80 GiB, and expanded source through 40 GiB. Raising bounds requires an intentional schema and compatibility decision. The M01 worker can support a narrower tested subset; currently PNG rendering is the smoke path and OpenEXR remains uncertified.

Device policy is exactly `CPU`, `OPTIX`, or `OPTIX_WITH_CUDA_FALLBACK`. GPU-to-CPU fallback is never implicit. Scene and object paths reject absolute paths, traversal components, backslashes, Windows drive syntax, and control characters. Archive extraction must separately reject symlinks, archive metadata escapes, and actual expansion beyond storage limits.

A frame manifest contains one primary artifact, followed by at most one JPEG preview. A successful task summary requires at least one immutable frame-manifest pointer and forbids an error. Partial and failed summaries may contain already published frames. An error's code must match the outcome when present. Application settlement must still check expected frame membership, exact artifacts, the claim winner, cancellation, and canonical frame state; SUCCESS is not proof of job completion.

## Worker invocation

The worker receives only immutable request coordinates:

```sh
python -m workers.blender \
  --manifest-bucket BUCKET \
  --manifest-key KEY \
  --manifest-version VERSION_ID \
  --manifest-sha256 WHOLE_MANIFEST_SHA256
```

Its environment includes `BF_COORDINATION_TABLE` and `AWS_BATCH_JOB_ID`. The precreated coordination key is `PK=I#<installationId>#RUN#<runId>`, `SK=TASK#<taskId>#ATTEMPT#<attempt>`; attempt is an unpadded decimal integer. `requestDigest` on the coordination record is `sha256:<whole manifest hash>`, never a field inside the request itself. Embedding its own digest would be circular.

Numeric worker exit codes are defined once in `schemas/worker-exit-codes.json` and exported in both languages as `WORKER_EXIT_CODES`. `SUCCESS=0`, `DUPLICATE_EXECUTION=10`, `CANCELLED=20`, `INVALID_SCENE=30`, `INCOMPATIBLE_RUNTIME=31`, `RESOURCE_EXHAUSTED=32`, `TRANSIENT_IO=40`, `RENDER_FAILED=50`, and `INTERNAL_WORKER_ERROR=70`. Exit codes classify execution; they do not authorize canonical artifacts or retries.
