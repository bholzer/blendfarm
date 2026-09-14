# Blendfarm rebuild

Blendfarm is being rebuilt as a self-hosted Blender render farm with a static web
client, serverless control application, immutable S3 assets, and AWS Batch workers
that scale to zero. The default network has no NAT gateway or paid interface
endpoints.

**Status:** foundation and an exercised worker/network candidate. Real cold AWS
utility/CPU and NVIDIA OptiX renders, permission failures/recovery, and physical
drain have been observed. M01 remains open for distribution and release-clearance
gates; this branch is not a usable application or published release.

The implementation contract is [the plan](docs/implementation-plan.md). Read
[current progress](docs/progress.md) for test evidence, unresolved gates, and the
next step. The legacy Rails application remains on `main`.

## Development

Use the exact Node, Python, npm, and uv versions in the repository's runtime files
and package metadata. Install the locked dependencies, then run the aggregate
quality gate:

```sh
npm ci
uv sync --frozen
npm run check
```

The checks enforce formatting, strict types, complexity, nesting, function size,
and behavior tests across TypeScript and Python. Passing these checks establishes
local evidence; it does not certify networking, GPU drivers, or AWS behavior.

The web client and API are reserved boundaries for dependent milestones. There is
no running web/API development environment yet. See the worker and infrastructure
guides for the implemented smoke workflow.

## Repository boundaries

| Path                    | Responsibility                                       |
| ----------------------- | ---------------------------------------------------- |
| `apps/web`              | Future static React client                           |
| `apps/control`          | Future Lambda entry points and domain services       |
| `packages/contracts`    | Shared wire schemas, TypeScript validation, fixtures |
| `packages/aws-adapters` | Future AWS boundary adapters                         |
| `workers/contracts`     | Python loading of shared schemas                     |
| `workers/blender`       | Worker wrapper, Blender driver, image build inputs   |
| `infra`                 | CDK smoke stack and infrastructure assertions        |
| `tools/smoke`           | Bounded cloud smoke preparation and evidence         |
| `fixtures/scenes`       | Reproducible scene generation                        |
| `docs`                  | Plan, decisions, reviews, operations, progress       |

Implementation uses disjoint agent assignments and a separate review after each
stage. See [AGENTS.md](AGENTS.md) for the working contract.

## Installation and cost

The eventual installer consumes published CloudFormation templates and regional
images; it will not need a developer toolchain. Those release artifacts do not
exist yet. Developer smoke instructions are not the final installation flow.

Zero configured worker minimum and no fixed network appliances lower idle costs.
Retained files, images, logs, database storage, and service requests can still be
billed. During work, compute, disks, public IPv4, and transfers also have costs.
Resource and timeout limits are controls, not a guaranteed dollar cap.
