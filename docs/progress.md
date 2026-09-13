# Rebuild progress

Updated: 2026-09-13. Branch: `rebuild/serverless-v1` (local orphan branch).

## Current milestone

M00 foundation and M01 worker/network preparation are in progress. The application
is not implemented and this branch is not an installable release.

## Work allocation

| Workstream     | Owned paths                                              | Delivery                                                  |
| -------------- | -------------------------------------------------------- | --------------------------------------------------------- |
| Foundation     | Root tooling, CI, quality scripts, future app boundaries | Pinned, repeatable quality checks                         |
| Contracts      | `packages/contracts`, `workers/contracts`                | Shared validated worker protocol and fixtures             |
| Worker         | `workers/blender`, `fixtures/scenes`                     | CPU/GPU worker, images, sample generation, behavior tests |
| Infrastructure | `infra`, `tools/smoke`, network smoke guide              | No-NAT stack, assertions, bounded AWS test procedure      |
| Orchestrator   | Plan, decisions, progress, integration                   | Independent review, fixes, validation, publication        |

## Evidence and review

Implementation and independent reviews are still underway. Final counts and
commands will be recorded after the integrated checks finish.

## External state

- Legacy `main` is unchanged at `d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.
- The GitHub integration rejected an initial write with HTTP 403. No new remote
  branch or successful publication has been verified.
- No AWS resources have been created or changed.
- No real CPU/GPU render, cold image pull, or drain audit has run.

## Next gate

Finish and review M00/M01 code, run the integrated local checks, then obtain a
writable repository connection and an authorized AWS test account. Build the
pinned candidate images, run the one-frame CPU and GPU smoke workloads, collect
network/output/claim evidence, and verify the farm drains. Resolve failures before
advancing to the application's dependent milestones.
