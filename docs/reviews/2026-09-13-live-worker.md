# Live worker baseline and recovery review

Scope: authorized trusted-candidate testing in `us-east-2`, not release clearance.
Main owns AWS mutations. `PortabilityReview`, `ColdEvidenceReview`,
`RetiredHostReview`, and `BaselineProofReview` independently reviewed source or
saved evidence without running validation or making cloud mutations.

## Accepted narrow baseline

The corrected utility, CPU, and GPU Spot jobs each returned `SUCCEEDED`, exit 0,
one native attempt, and one validated 320 × 180 PNG at eight samples. Request,
provider, exact ECS image digest, consistent coordination winner, execution ID,
and versioned frame manifest agree. Source SHA-256:
`c0badd681c748194b1e29c75edfd5be6ed38774ee51533db317dce43eb9c4197`.

| Profile       | Physical Batch job                     | Creation to start | Image pull |  Render |
| ------------- | -------------------------------------- | ----------------: | ---------: | ------: |
| Utility retry | `352a7824-e51f-462a-a27a-6b38a5416cd1` |          55.148 s |   25.881 s | 1.472 s |
| CPU           | `eef60894-de40-4f0b-a5b8-3c4904c505b6` |          49.282 s |   21.411 s | 0.752 s |
| GPU Spot      | `802c1e71-9dd8-49f4-9c83-31f4f4ce9e29` |         184.742 s |   12.241 s | 2.443 s |

These are individual tiny-scene observations, not performance guarantees or a
comparison of useful GPU throughput. Main's collector verified exact object
versions, checksums, decoded PNG pixels and dimensions; Main visually inspected
actual AWS output. The reviewers did not independently recompute hashes.

The GPU used `OPTIX` on `NVIDIA L4`, with no CPU fallback, on a new `g6.xlarge`
Spot instance `i-07ad53b174b88bd81`, AMI `ami-0330691dbc11ff3d6`. The root was
120 GiB, encrypted gp3. ECS reports NVIDIA driver `580.159.03`; this is not an
`nvidia-smi` probe. The observed metadata options requested tokens and hop limit 1,
but their state remained `pending`; direct endpoint enforcement was not tested.

The scoped VPC has no NAT gateway or paid interface endpoint. Workers use the
no-ingress security group with TCP 443 egress; S3 and DynamoDB gateway endpoints
and public routes are present. The VPC's unused AWS default security group is not
the worker group. Fargate task and EC2 host public IPv4 assignment were observed.

Utility and CPU drain were observed by 2026-09-14 00:20:37.150Z and
00:24:32.678Z respectively, 6.856 s and 9.617 s after Batch stoppedAt. The GPU's
original observer saw its retiring host/interface, then stopped on the collector
bug below. A later inventory still contained its detached interface at
00:39:56.771Z; the corrected observer saw empty scoped inventory by 00:46:49.635Z.
This bounds full resource drain; it does not establish an exact completion time
across that observation gap. Exact ENI and EBS reads subsequently returned typed
NotFound. Both had `DeleteOnTermination=true`; no manual instance, interface or
volume deletion was performed. Desired/minimum GPU capacity returned to zero.

## First cloud failure and source correction

The original utility job `33b9169c-aa8a-4a8a-80af-0388beb968a1` pulled the image,
claimed work and passed CPU runtime probing, then returned `INVALID_SCENE`, exit
30, with no frames. The old source and its immutable S3 identity are preserved.
Blender's save-time relative remapping made an image-owned brush path resolve
under `/scratch/opt/` after worker relocation. The generator now preserves its
absolute runtime paths; production dependency validation remains unchanged.

The strengthened local smoke reproduced the failure before that correction and
rendered afterward. It now uses production `prepare_scene` in a fresh temporary
workspace, retaining the original generated sample. Independent review found a
repeat-output regression in the first helper change; it was reproduced as
`FileExistsError`, corrected, and verified with two successful real CPU runs in
the same output directory. The user then authorized exactly one additional
utility job, within the original planning contingencies. Its success is the
utility result above, not a rewrite of the failed attempt.

## Retired-host collector correction

EC2 omits `VpcId` after termination. The original GPU observer indexed that field
unconditionally and stopped after 20 `KeyError`s. That original summary remains
`incomplete`; its errors and snapshots were preserved.

The observer now accepts an absent VPC only for the exact ECS-bound terminated
instance. A foreign instance, foreign VPC, or live/unknown-state host without VPC
still fails closed. A VPC-less retired record supplies no new `hostAmi` coverage.
Four regression cases include two pre-fix failures; all 17 observation tests pass
afterward. The corrected read-only CLI ran against the actual retired host and
observed physical drain with zero errors. Its new session correctly still lacks
historical `hostAmi` and `publicAddress` credit, and remains `incomplete` with exit 2. Historical runtime evidence and later drain evidence are combined explicitly;
neither session's status was relabelled.

`RetiredHostReview` closed the source/identity-boundary correction.
`BaselineProofReview` accepted the narrow combined baseline evidence without
certifying billing or the remaining gates. `npm run check` passed 225 tests and
all existing quality gates; the synthesized template hash remained identical to
the deployed reviewed template.

## V11: separate denials and restored-access recovery

`V11EvidenceReview` independently accepted the saved execution evidence. The
three denies named only the exact source object, publisher CPU repository, or
test log group, on the applicable stack-owned worker/execution role. Each was
removed after terminal settlement and before subsequent diagnostics/preparation.
Both roles were explicitly checked for absence of `BlendfarmSmokeV11Deny` before
the final recovery job; submission followed that check by at least 60 seconds.

| Case                | Physical Batch job                     | Observed result                                                                                                                  |
| ------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| S3 source read      | `e3584ec4-063d-46b0-be79-997e72306ab5` | FAILED, exit 31, claimed work, `INCOMPATIBLE_RUNTIME` with AWS AccessDenied, zero frames                                         |
| ECR repository read | `e2b3050a-2ce1-42c0-959d-14e1ccff6306` | FAILED before worker startup, `CannotPullContainerError`, manifest HEAD 403, no claim or attempt objects                         |
| CloudWatch logging  | `80ddcc6b-04c9-456d-8d0d-4d2bd6927550` | FAILED before worker startup, `ResourceInitializationError`, explicit `logs:CreateLogStream` denial, no claim or attempt objects |
| Access restored     | `b4377b3c-e1b3-43a4-a186-a56da625922c` | SUCCEEDED, exit 0, matching claim/execution/image, one validated 320 × 180 PNG                                                   |

There were exactly eight authorized physical jobs across the complete test,
including the original fixture failure and its separately approved retry. Every
job has one Batch attempt. Provider-internal image-pull/log-initialization retries
remain visible in their raw reasons; they are not extra Batch submissions.
There was no On-Demand GPU fallback, quota change, region/type expansion, or
unresolved submission/stop.

All four V11 tasks physically drained. The ECR/logging observers had zero errors
but correctly reported incomplete worker claim/pull coverage because startup was
denied. The S3 observer and final recovery observer were complete with zero
errors. Recovery's 88-snapshot session observed terminal-and-drained by
2026-09-14 01:16:02.313Z. Main's collector verified its immutable artifact,
checksum, dimensions and decoded pixels; Main visually inspected the AWS frame.

`CleanupBoundaryReview` found no blocking issue in the exact 35-resource stack
binding, retained-resource scope, or four publisher image revisions. It required
fresh settlement/identity checks, complete evidence preservation and typed
post-delete proof; that plan review does not itself certify deletion.

## Executed scoped cleanup

Main preserved all 30 object versions (3,716,548 bytes), eight coordination items,
seven fully paginated log streams and all four regional manifest/scan revisions.
Fresh checks confirmed eight terminal single-attempt jobs, no unresolved local
state, empty queues/network inventory, zero GPU capacity and no temporary denies.
The immutable stack ARN's 35 bindings were unchanged before deletion.

The stack reached DELETE_COMPLETE. Its three retained resources were then
separately purged and deleted; both exact publisher repositories and all four
recorded image revisions were removed within the authorized retention window.
Post-delete reads established typed absence/empty inventories for those targets,
the VPC/network, IAM roles/profile, queues/environments, Auto Scaling group and
both launch templates. The exact GPU ENI/EBS were absent and the host terminated.
The full mutation/absence receipts and preservation indexes are in
`build/smoke/live-20260913/cleanup-result.json` and `retained-data/`.

The retained bucket lost its reserved CloudFormation tags after detachment.
Cleanup stopped and reconciled its saved immutable-stack DELETE_SKIPPED binding,
unchanged installation/purpose tags and all 30 unchanged version IDs/lengths.
Table creation/ARN/items and log-stream names/creation times also remained
unchanged; final log cursors showed no later data. No namesake was adopted.

Historical jobs, three inactive definition revisions and three inactive ECS
clusters remain visible. The `instant` fleet record
`fleet-0bb777b7-64a4-66a7-2c12-2baa3b59a1cb` remains labelled active, but its sole
host is terminated and its Auto Scaling group/templates are gone. AWS defines
this as a [synchronous one-time request](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-fleet-request-type.html),
not capacity maintenance. The record was left unchanged; no manual host/ENI/EBS
deletion was needed. Existing environments and account service-linked roles were
not deleted. No active/billable resource in the specified test scope was found;
final billing is still unverified.

`FinalDrainReview` independently accepted the executed scoped cleanup, including
the detached-bucket reconciliation and explicitly retained one-shot fleet record.
`FinalHandoffReview` found two documentation defects: an overstated explanation
for ECR policy rejection and a stale “unexecuted” V11 label. Main corrected both:
the ECR rejection cause remains unisolated because policy input mode also changed,
and V11 is recorded as executed while new runs require fresh authorization.
The original review reports remain preserved rather than rewritten.

## Qualifications

- Authenticated cross-account pulls prove this individually allowed test account,
  not G03's no-enrollment distribution contract.
- The two completed image scans retain 34 findings each, including four rated
  critical. The security decision is limited to the frozen trusted fixture;
  production/untrusted-scene and license clearance remain open.
- The updated local smoke helper is newer than the embedded developer helper in
  the published candidates. The 16 production Python files remain unchanged.
- The $10 baseline and $2 V11 amounts are planning contingencies, not AWS-enforced
  caps or finalized billing. The observed Spot quote is not an invoice.
- V11 and cleanup acceptance do not expand the trusted-candidate scope. The
  supported catalog remains empty; this review does not authorize M02 advancement.

Raw evidence lives under ignored `build/smoke/live-20260913/`, including separate
per-workload observer sessions and full independent review reports. Credentials
and signed URLs are excluded.
