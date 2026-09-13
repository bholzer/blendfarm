# Rebuild progress

Updated: 2026-09-13. Branch: `rebuild/serverless-v1` (local orphan branch).

## Current milestone

**M00 is complete locally. M01 implementation preparation is complete; its live
acceptance gate is blocked.** M02–M08 have not started because the plan requires
the cold worker/network proof before dependent application work. This branch is
not an installable release or a functioning web application.

The implementation commit is `9b2cc20dd203c849734b1e90ce14cd7a43b0153e`.
The exact passing aggregate-check revision, including the worker documentation
formatting fix, is `339ebafbe99c878ac899100b4a86456862202478`. Subsequent handoff
commits change documentation only.

## Work allocation

| Workstream     | Owned paths                                              | Delivery                                                  |
| -------------- | -------------------------------------------------------- | --------------------------------------------------------- |
| Foundation     | Root tooling, CI, quality scripts, future app boundaries | Pinned, repeatable quality checks                         |
| Contracts      | `packages/contracts`, `workers/contracts`                | Shared validated worker protocol and fixtures             |
| Worker         | `workers/blender`, `fixtures/scenes`                     | CPU/GPU worker, images, sample generation, behavior tests |
| Infrastructure | `infra`, `tools/smoke`, network smoke guide              | No-NAT stack, assertions, bounded AWS test procedure      |
| Orchestrator   | Plan, decisions, progress, integration                   | Independent review, fixes, validation, publication        |

## Evidence and review

Four disjoint implementation agents completed their assignments. Separate review
passes covered the foundation, contracts, worker, and infrastructure; every
reported blocking finding was corrected and independently rechecked. See
`docs/reviews` for findings and verification.

`npm run check` passes at the revision above: formatting, complexity/readability
lint, strict TypeScript/mypy, contract generation drift, CDK synthesis, and **205
tests**. See [validation evidence](validation-2026-09-13.md) for exact counts,
runtimes, and limits. Remote GitHub Actions has not run for this branch.

Implemented behavior includes exact-version/checksum S3 I/O, conditional worker
claims, explicit CPU/OptiX policy, guarded rendering and transfers, validated PNG
publication, immutable request contracts, and a bounded no-NAT cloud smoke
workflow. The worker image catalog deliberately has no certified entries.

The current worker supports the M01 RENDER/PNG path. Preflight, EXR/preview/archive
work, owner authentication, uploads/UI, durable application scheduling, canonical
frame commits, recovery workflows, and installation releases remain future work.

Decisions 0001–0004 record the orphan branch, evidence gate, toolchain exception,
and worker contract. The four core tenets remain unchanged.

## External state

- Legacy `main` is unchanged at `d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.
- The GitHub integration rejected an initial write with HTTP 403. No new remote
  branch or successful publication has been verified.
- No AWS resources have been created or changed.
- No real CPU/GPU render, cold image pull, or drain audit has run.
- There is no Docker/Blender execution runtime or configured AWS account in this
  session. The code was preserved as a source archive and self-contained Git
  bundle because remote publication is blocked.

No known blocking local defect remains in the reviewed scope. Unproved risks
include binary/OS/GPU/AMI compatibility, cold public-IP networking, cross-account
image distribution, live AWS consistency/IAM behavior, and actual startup/drain
cost. Passing local tests does not resolve them.

## Next gate

1. Restore the Git bundle if needed and publish `rebuild/serverless-v1` through a
   repository connection with write access. Never force-push or replace `main`;
   see [publishing instructions](publishing.md).
2. Select an authorized dedicated AWS test account and a Docker-capable build
   environment. The plan's section 29 does not itself authorize paid deployment.
3. Select a currently supported patched Blender release, verify official archive
   and base image provenance, and build/publish exact regional CPU/GPU digests.
4. Follow [the concrete smoke procedure](network-smoke.md): review the synthesized
   template/change set, run sequential tiny utility/CPU/GPU Spot workloads, record
   output/claim/log/public-IP/cold-pull evidence, and prove V20 drain and cleanup.
5. Resolve any failure before marking M01 complete and beginning M02 persistence
   and reliable work identity.

Required external actions: repair GitHub integration write access; provide the
test account/build environment and authorize the bounded paid test and cleanup.
There are no outstanding design questions requiring a new architecture plan.
