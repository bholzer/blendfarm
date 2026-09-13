# ADR 0004: Freeze the M01 render contract before application work

Status: accepted for M00/M01 preparation, 2026-09-13.

JSON Schemas are the shared wire authority. TypeScript types are generated and
validated with Ajv; Python loads the same schemas locally. Schema URIs are
identifiers, not runtime network dependencies. Shared fixtures exercise valid,
invalid, malformed-byte, and canonical-configuration cases in both languages.

The initial worker implements the `RENDER` task kind and PNG primary output.
`INSPECT`, `ARCHIVE`, EXR decoding, previews, and application canonical frame
commits remain later milestone work. An accepted schema value is not a claim
that a particular worker supports every future capability.

S3 keys include an installation prefix in addition to run/task/attempt/physical
execution identity. Exact version IDs and SHA-256 values travel with immutable
objects. The coordination table is the only worker-writable DynamoDB table.
The worker claims before downloading a scene, never steals a stale claim, and
does not silently substitute CPU for a requested GPU backend.

Configuration digests cover source and rendering identity, while operational
placement choices stay separate. Mathematical JSON integers such as `1.0` have
the same validated meaning as `1`; worker parsing normalizes them before forming
keys, paths, or Blender API calls.

The image catalog has no certified entries. `4.5.3` in protocol fixtures is an
example, not a recommendation of a current patched release. G01 selects the
actual supported release, verifies upstream checksum/base image provenance, builds
CPU/GPU images, and records real fixture evidence. The smoke stack accepts only
explicit regional image digests and an explicit candidate GPU AMI.

This contract adds no persistent service. It preserves predictable resource
choices and makes failures diagnosable before the full install/UI work begins.
