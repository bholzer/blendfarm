# Runtime and AWS readiness continuation review

Two disjoint implementation agents prepared runtime inputs/image recipes and the
AWS readiness/runbook. Two independent reviewers, `RuntimeReview` and
`ReadinessReview`, reviewed those completed slices. The orchestrator reproduced
runtime defects, integrated fixes, and requested independent rechecks after the
next integration stage. No reviewer executed AWS mutations or certified an image.

## Findings resolved before advancement

| Priority | Finding                                                                                                            | Correction and evidence                                                                                                                                                                                           |
| -------- | ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| P1       | The image build accepted numeric LTS versions but the consuming driver still compared the decorated display string | Compare `bpy.app.version` to the exact numeric request. Real Blender initially failed; the corrected real CPU probe/render pass and a different numeric release rejects.                                          |
| P1       | `--load` plus OCI export left an OCI index referencing an absent Docker manifest                                   | Explicit Docker-first, OCI-last outputs. The missing blob was reproduced; both corrected layouts passed complete descriptor hash/size closure and matched loaded image configurations.                            |
| P2       | V11 diagnostic failure after provider settlement could bypass temporary deny-policy restoration                    | Remove and verify the exact temporary policy immediately after terminal-status verification, before logs/inventory/summary reads. Check both roles before final recovery. Independent recheck closed the finding. |

The real corrected-version fixture exposed a further integration defect: Blender's
factory scene references an existing image-bundled brush asset outside the source
package. The orchestrator allowed resolved existing dependencies only under the
source root or image-owned system DATAFILES root, with a symlink-escape regression.
The runtime reviewer independently rechecked this boundary and found no blocker.

The actual nonroot fixture also attempted `//.config`. Setting `HOME=/scratch`
after root build steps corrected the writable-home boundary; the final real
render emitted no such permission warning. The runtime reviewer rechecked the
Dockerfile placement and inheritance for both variants.

## Review conclusions and limits

- Runtime reviewer: no remaining blocking source finding after both rechecks;
  numeric identity, dependency containment, HOME, and exporter ordering agree.
- Readiness reviewer: no remaining blocking finding after restoration recheck;
  AMI/quota/pricing evidence, scoped authorization/cleanup, zero GPU On-Demand
  quota, and G03 limits match the recorded metadata and infrastructure interfaces.
- Reviews were read-only source/provenance reviews. Runtime proof belongs to the
  orchestrator's actual builds, hash checks, and Blender executions, recorded in
  [validation](../validation-2026-09-13.md#continuation-local-runtime-and-aws-readiness).
- The V11 shell reproduction used fake AWS functions locally: terminal jobs restore
  before failing inventory/missing-summary diagnostics; nonterminal jobs preserve
  denial. It proves shell ordering only, not IAM propagation or deployed recovery.
- No real NVIDIA render, ECR publication, AWS cold pull, permission-removal test,
  drain audit, cross-account G03, or vulnerability/license clearance is claimed.
