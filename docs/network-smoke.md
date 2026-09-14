# M01: worker and network proof

This is a developer validation stack, not the finished installer or application.
The authorized continuation published regional candidates and completed real cold
utility/CPU and NVIDIA OptiX renders, public-network/claim/output evidence, drain,
and three distinct permission-removal cases followed by successful recovery.
See [the live review](reviews/2026-09-13-live-worker.md) and
[current progress](progress.md) for exact scope, resource cleanup and remaining
gates. G03 no-enrollment distribution and release security/license clearance are
not established; M01 is not complete. The readiness snapshot below is historical,
not a claim that the subsequent live execution did not happen.

## What the candidate stack contains

| Component              | Configuration                                                                                                                                                    |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Network                | Dedicated IPv4 VPC; two public subnets in separate AZs; internet gateway; S3 and DynamoDB gateway endpoints on both route tables                                 |
| Worker security group  | No ingress; outbound TCP 443; default network ACL behavior                                                                                                       |
| Data                   | Private, versioned S3 bucket with SSE-S3; on-demand coordination table; 14-day CloudWatch log retention                                                          |
| CPU and utility        | One Fargate On-Demand queue; explicit public IP assignment; x86 Linux platform 1.4.0; 100 GiB ephemeral storage                                                  |
| GPU                    | Separate Spot and On-Demand queues, each attached to exactly one compute environment; zero minimum/desired vCPUs; 16-vCPU ceiling per environment                |
| GPU candidate hardware | Explicit AL2023 NVIDIA AMI ID; g5.xlarge or g6.xlarge; encrypted 120 GiB gp3 root volume; IMDSv2 required, response hop limit 1                                  |
| Images                 | Required regional ECR account/repository/digest inputs; no mutable tags or invented published digests                                                            |
| Attempts               | Nonroot UID/GID 10001; no privileged GPU containers or host mounts; one Batch attempt; 15-minute definition timeout, narrowed to 10 minutes by smoke submissions |

There are no NAT gateways, interface endpoints, Elastic IPs, load balancers, always-running worker instances, or Lambda VPC attachments. The stack creates no Lambda functions. Auto-assigned public IPv4 and worker disk/runtime remain active-work charges; retained S3 versions, DynamoDB data, and logs remain metered after compute drains. AWS Batch's maximum vCPU setting can be exceeded by one instance under documented allocation behavior; it is not a hard dollar cap.

Fargate and EC2 hosts need public HTTPS access to ECR/ECS/CloudWatch; image layers use the S3 gateway. Its endpoint policy explicitly includes the regional ECR layer bucket. The DynamoDB endpoint permits only GetItem and UpdateItem on coordination. Endpoint routing does not replace IAM authorization. No unconditional S3 deny on SourceVpce is present, so later browser and non-VPC Lambda access remains possible.

Worker IAM allows installation-prefixed input/control reads, attempt-prefix writes, and coordination GetItem/UpdateItem with a LeadingKeys installation condition. It grants no deletes, Batch submission, or App/Work writes. The EC2 host and execution roles have separate ECR/log permissions. ECR GetAuthorizationToken uses Resource `*` because that API does not support repository-level resource permissions; image read actions name only the two repositories. ECS agent registration, discovery, polling, and state reporting use a regional condition and Resource `*` where agent APIs need it. The Batch service-linked role is AWS-managed and is created by the service when needed. Spot uses SPOT_PRICE_CAPACITY_OPTIMIZED, so no custom Spot Fleet role is introduced.

The no-ingress security group is not a claim about malicious-scene isolation or metadata blocking. Verify task credentials, the IMDSv2 path, host disk overhead, and the exact driver/OptiX combination during the real GPU run. The candidate instance allowlist is deliberately not a compatibility certification.

## Offline checks

From the repository root:

```sh
npm ci
uv sync --frozen
npm run test --workspace @blendfarm/infra
npm run typecheck --workspace @blendfarm/infra
npm run synth --workspace @blendfarm/infra
uv run pytest tools/smoke/tests
uv run python -m tools.smoke --help
```

Synthesis writes `infra/cdk.out/BlendfarmNetworkSmoke.template.json`, performs no AWS lookups, requires no CDK bootstrap stack, and deploys nothing. The infrastructure workspace alone skips dependency declaration checking because CDK 2.269.0 declarations conflict with `exactOptionalPropertyTypes`. Own source remains strictly checked. One documented `IStackSynthesizer` boundary assertion addresses the same upstream optional-property declaration; it enables CDK's supported bootstrapless synthesizer.

## Read-only readiness snapshot: 2026-09-13

The authorized profile was `uo-sandbox-admin`, in `us-east-2`. STS returned the
selected account successfully; only `Account` was retained, not the caller ARN or
user/session identifier. Raw, ignored evidence is in `build/smoke/readiness/`.
`commands.json` records exact AWS CLI argv, timestamps, region, and exit status;
`summary.json` and `cost-proposal.json` are derived planning records, **not**
CloudFormation parameters or supported image catalog entries.

### Exact GPU candidate

| Field                       | Observed value                                                                                                                         |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Public SSM parameter        | `/aws/service/ecs/optimized-ami/amazon-linux-2023/gpu/recommended`, version **78**, last modified **2026-09-03T15:07:10.407Z**         |
| Ohio AMI ID                 | **`ami-0330691dbc11ff3d6`**                                                                                                            |
| Exact AMI name              | `al2023-ami-ecs-gpu-hvm-2023.0.20260901-kernel-6.1-x86_64-ebs`                                                                         |
| Owner/state                 | Amazon owner **`591542846629`**, public, `available`                                                                                   |
| Architecture/boot           | `x86_64`, HVM, `uefi-preferred`, IMDSv2 support                                                                                        |
| Root mapping                | `/dev/xvda`, EBS gp3, source volume 30 GiB, delete-on-termination; launch template overrides to **encrypted 120 GiB**                  |
| Created / deprecation       | **2026-09-02T02:01:06Z** / **2028-09-02T02:01:06Z**                                                                                    |
| Source image name           | `al2023-ami-minimal-2023.12.20260831.0-kernel-6.1-x86_64`                                                                              |
| Published software metadata | NVIDIA **580.159.03**, ECS agent **1.106.2**, Docker **25.0.16**, containerd **2.2.5**, runc **1.3.5**                                 |
| First proposed GPU type     | **`g6.xlarge`**: 4 vCPUs, 16 GiB RAM, one NVIDIA L4 GPU; `g5.xlarge` is a separately selected A10G alternative, not automatic fallback |

Provenance is `ecs-al2023-gpu-recommended.json`, `ecs-al2023-gpu-image.json`,
`instance-types.json`, and `ecs-ami-release-20260901.json`. The exact AMI name in
SSM and EC2 matches the GPU section of the
[AWS ECS AMI 20260901 release](https://github.com/aws/amazon-ecs-ami/releases/tag/20260901).
The driver is **release metadata**, not an observed `nvidia-smi` result. The
[ECS GPU documentation](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ecs-gpu.html)
lists both families; it does not prove this worker's Blender/OptiX combination.
Do not mark G02 passed without the cold GPU render and actual driver/device evidence.

### Access, quota, and capacity are different checks

| Check                                                                         | Observed result                                                                                        | Consequence                                                                                              |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------- |
| STS, public SSM, EC2 describes, Service Quotas, CloudWatch usage, Pricing API | Read access succeeded                                                                                  | Does **not** establish CloudFormation/IAM/PassRole/ECR-push permissions or authorize writes              |
| Fargate On-Demand vCPU, `L-3032A538`                                          | **140**                                                                                                | Sequential utility needs 2, CPU needs 4; last-hour reported maximum usage was 0                          |
| All G and VT Spot Instance Requests, `L-3819A6DF`                             | **8 vCPUs**                                                                                            | One 4-vCPU GPU candidate fits; recheck shared-account usage immediately before submission                |
| Running On-Demand G and VT instances, `L-DB2E81BA`                            | **0 vCPUs**                                                                                            | GPU On-Demand cannot run under this quota and is not authorized; no quota increase was requested         |
| G-family usage                                                                | CloudWatch returned no datapoints; filtered EC2 instances and open/active Spot requests returned empty | Missing metrics are not proof of zero usage; the later EC2 reads improve the snapshot, not a reservation |
| `g5.xlarge`, `g6.xlarge` offerings                                            | Both in `us-east-2a`, `us-east-2b`, `us-east-2c`                                                       | Offerings and historical prices do **not** prove currently allocatable Spot capacity                     |
| Dedicated stack `blendfarm-network-smoke`                                     | `DescribeStacks`: does not exist                                                                       | Create only after authorization; stop rather than adopt if it appears before deployment                  |
| Proposed ECR repositories `blendfarm-smoke-cpu`, `blendfarm-smoke-gpu`        | Each `DescribeRepositories`: `RepositoryNotFoundException`                                             | These exact names are available candidates, not published repositories or worker digests                 |

The existence checks name only the proposed dedicated resources; they are not an
inventory of every environment in the account. The stack/repository not-found
responses are recorded in `dedicated-*.stderr.txt`, not misreported as access
denials. Quotas, usage, offerings, and Spot history are in their corresponding
`*-quota.json`, `*-usage.json`, `fargate-quotas.json`, `gpu-spot-requests.json`,
`instance-offerings.json`, and `spot-price-history.json` artifacts.

Refresh the changing prerequisites before authorization is executed. These
commands are read-only; retain their output under a new readiness snapshot:

```sh
export AWS_PROFILE=uo-sandbox-admin AWS_REGION=us-east-2 AWS_DEFAULT_REGION=us-east-2
export AWS_PAGER=
aws sts get-caller-identity --region us-east-2 --query '{Account:Account}'
aws ssm get-parameter --region us-east-2 \
  --name /aws/service/ecs/optimized-ami/amazon-linux-2023/gpu/recommended
aws ec2 describe-images --region us-east-2 --owners amazon --include-deprecated \
  --image-ids ami-0330691dbc11ff3d6
aws ec2 describe-instance-type-offerings --region us-east-2 \
  --location-type availability-zone --filters Name=instance-type,Values=g5.xlarge,g6.xlarge
aws service-quotas get-service-quota --region us-east-2 \
  --service-code fargate --quota-code L-3032A538
aws service-quotas get-service-quota --region us-east-2 \
  --service-code ec2 --quota-code L-3819A6DF
aws service-quotas get-service-quota --region us-east-2 \
  --service-code ec2 --quota-code L-DB2E81BA
aws cloudformation describe-stacks --region us-east-2 --stack-name blendfarm-network-smoke
aws ecr describe-repositories --region us-east-2 --repository-names blendfarm-smoke-cpu
aws ecr describe-repositories --region us-east-2 --repository-names blendfarm-smoke-gpu
```

Do not silently substitute a newly recommended AMI. If metadata changes, review
and record a new pinned candidate before constructing deployment parameters.
The [public SSM retrieval contract](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/retrieve-ecs-optimized_AMI.html)
explains the lookup path. Reproduce usage/pricing reads with `commands.json`;
Pricing uses its **`us-east-1` API endpoint with Ohio product filters**, not
Virginia workload prices.

### Bounded cost proposal, not a billing guarantee

Current Ohio public prices were obtained from AWS Price List `GetProducts`,
with the following exceptions: the official ECR pricing page supplied storage
and same-region transfer rates after ECR Pricing API filters returned empty;
the VPC pricing page supplied public IPv4 pricing. No free tier, credits, Savings
Plan, or Spot discount is needed for the conservative proposal.

| Meter                                               | Price used                                                                                       |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Linux/x86 Fargate                                   | $0.04048/vCPU-hour + $0.004445/GiB-hour                                                          |
| Fargate additional ephemeral storage                | $0.000111/GiB-hour for **80 GiB** beyond the included 20                                         |
| `g6.xlarge` / `g5.xlarge` Linux On-Demand benchmark | $0.8048 / $1.006 per instance-hour                                                               |
| Last 24-hour Spot observations, across offered AZs  | `g6.xlarge` $0.3969–$0.4073/hour; `g5.xlarge` $0.5241–$0.5432/hour; historical observations only |
| gp3 baseline storage                                | $0.08/GiB-month; no extra provisioned IOPS/throughput                                            |
| Auto-assigned public IPv4                           | $0.005/address-hour                                                                              |
| ECR / S3 Standard storage                           | $0.10 / $0.023 per GB-month                                                                      |
| CloudWatch Logs                                     | $0.50/GB ingested + $0.03/GB-month stored                                                        |

Allow a full billed hour for each Fargate task, including download/startup/stop:
utility (2 vCPU, 8 GiB) **$0.13040**, CPU (4 vCPU, 8 GiB) **$0.21136**, each
including its disk and IPv4. For GPU, conservatively use the **higher g5
On-Demand price even when selecting g6 Spot**, plus 120 GiB gp3 and IPv4:
**$1.02529 per instance-hour**. This is a pricing benchmark, not permission to
change purchase model. Refresh Spot prices and stop for repricing if the benchmark
is no longer conservative.

The baseline submits exactly one job on each of utility, CPU, and GPU Spot,
sequentially, with no resubmission. A two-GPU-instance-hour startup/drain allowance
plus the two Fargate hours totals approximately **$2.77** including:

- At most 20 GiB combined stored candidate images retained for 24 hours: $0.072.
- 0.1 GiB logs ingested plus 24-hour log retention: $0.051.
- 0.1 GiB S3 versions for 24 hours: under $0.001.
- $0.25 reserve for DynamoDB, S3 requests, evidence downloads, and API usage.

Actual image sizes must fit that allowance before pushing; if they do not, reprice
rather than pretending metadata gives their final size. Monthly storage is
prorated using a conservative 28-day month. Same-region ECR pulls have no transfer
charge; outbound evidence downloads and retained versions still count.

Do not rely on the current 8-vCPU quota as a spend control. The unchanged template
has a 16-vCPU ceiling and documented one-instance overshoot. Five GPU
instance-hours (four xlarge instances plus one) instead of two give an expanded
planning estimate of **$5.84**. Request **$10 total baseline contingency**, not a
claim that AWS enforces a $10 cap. This does not authorize intentionally filling
the environment or launching GPU On-Demand.

The operator must remain present, inspect jobs/instances every five minutes,
allow the existing 30-minute wait plus five-minute stopping window, and begin
authorized shutdown if settlement/drain is still unresolved at 40 minutes after
a submission, unexpected extra capacity appears, or the running estimate reaches
$8. Do not admit the next job before drain. A full hour is the planning allowance
per phase, not an AWS startup or termination guarantee; failed cancellation,
CloudFormation deletion, or retained storage can exceed it. Preserve unresolved
state and report ongoing charges instead of claiming a hard cap.

The optional V11 procedure below is **outside those three submissions**. Separately
authorize up to **$2** for three negative utility jobs and one final restored-policy
utility job, sequentially, with the same time bounds. GPU host-role negative
tests and cross-account distribution tests need their own authorization and estimate.

Price evidence: `price-fargate-vcpu.json`, `price-fargate-memory.json`,
`price-fargate-ephemeral.json`, `price-g5.json`, `price-g6.json`, `price-gp3.json`,
`price-s3-standard.json`, `price-logs-ingestion.json`, and
`price-logs-storage.json`. Primary references:
[Price List API](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/using-price-list-query-api.html),
[Fargate billing duration/storage](https://aws.amazon.com/fargate/pricing/),
[EBS billing](https://aws.amazon.com/ebs/pricing/),
[ECR storage/transfer](https://aws.amazon.com/ecr/pricing/), and
[IPv4 billing](https://aws.amazon.com/vpc/pricing/).

### Exact approval and missing inputs

Before asking to execute, attach the reviewed template checksum, exact local
build provenance, two real regional ECR image digests after an authorized push,
the verified account from `caller-account.json`, and a unique `InstallationId`.
No complete `parameters.json` can exist before the actual ECR digests exist.
CloudFormation resource-creation/IAM consent, image-push permissions, and the
operator's effective `PassRole`/Batch permissions remain unexercised.

Request authorization explicitly for these separate actions:

1. **Artifact publication:** create only `blendfarm-smoke-cpu` and
   `blendfarm-smoke-gpu` in the verified account's `us-east-2` registry, immutable
   tags, AES-256 encryption, no paid enhanced scanning, replication, or signing;
   push only the reviewed CPU/utility and GPU `linux/amd64` candidates. No public
   repository policy or cross-account enrollment is implied.
2. **Baseline paid test:** create/review/execute only the
   `blendfarm-network-smoke` CREATE change set with its dedicated generated
   VPC/subnets/gateways, bucket/table/log group, roles, launch template, Batch
   definitions/queues/compute environments and service-managed resources.
   Approve `CAPABILITY_IAM` and required service-linked-role creation. Select
   `ami-0330691dbc11ff3d6` and `g6.xlarge`; submit only the three sequential jobs
   above with $10 contingency. No On-Demand GPU submission, quota increase,
   region/type expansion, retries, or existing-environment changes.
3. **Optional V11 test:** add/remove only the temporary inline
   `BlendfarmSmokeV11Deny` policy on this stack's discovered worker/execution
   roles; run the four separately budgeted utility submissions. Do not detach or
   rewrite the stack's original policies, endpoint policies, or publisher policies.
4. **Stop and cleanup:** cancel/terminate only recorded smoke job IDs; disable
   only this stack's exact queues/compute environments if needed to prevent more
   launches; delete this dedicated stack after settlement. After copying evidence
   locally, explicitly authorize purging all object versions/delete markers and
   unfinished uploads from its exact retained bucket, deleting its exact retained
   coordination table/log group, and deleting the two newly created exclusive
   smoke repositories and their candidate images within 24 hours. Never delete an
   existing repository/environment or discover deletion targets by prefix alone.

Record physical IDs from stack resources and `inventory.json` **before** deletion.
Restore temporary deny policies before deleting roles. Retained-resource deletion
is separate from `delete-stack`; if it is not approved, retain and price those
resources explicitly (20 GiB of images alone is approximately $2/month).
Service-linked roles are account-level and must not be deleted as smoke cleanup.
If an orphaned instance/volume is not removed by stack-managed cleanup, report
its exact verified ownership/ID and obtain scoped remediation approval, not a
broad account cleanup.

**G03 remains unverified:** the authorized continuation uses `uo-production-admin`
only for the two dedicated ECR repositories and `uo-sandbox-admin` for installation
resources. An individually allowed test account proves only that pair's access;
it does not prove the required no-enrollment release distribution contract.

## Prepare an authorized AWS run

Run these steps only after the user authorizes the dedicated billable test and its cleanup. Default region is `us-east-2`; do not use an existing application stack. The utility profile exercises the utility resource/network path using a render; it does not implement the later INSPECT task. The baseline check is one utility frame, one CPU frame, and one GPU Spot frame, sequentially. On-Demand GPU is a separate explicit test, never an automatic fallback.

1. Build and publish candidate CPU/GPU images using the worker image instructions. Record the immutable image digests, Blender version, base-image provenance, and publisher repository policies. Images must be in `us-east-2`; cross-account pull access is an unresolved G03 test until verified from the installation account.
2. Refresh the exact candidate AMI and quotas from the readiness section. Record actual `nvidia-smi`/device evidence during the run, not merely the published driver metadata. Verify `/dev/xvda` and the encrypted 120 GiB override. Offerings are not available-capacity evidence. No automatic quota request or compute expansion is performed.
3. Create `build/smoke/parameters.json` as an AWS CloudFormation parameter array. Supply real values for InstallationId (unique stable lowercase ID, 8–40 characters), PublisherAccountId, CpuImageRepository, CpuImageDigest (64 hexadecimal characters without `sha256:`), GpuImageRepository, GpuImageDigest, GpuAmiId, and GpuInstanceType. There are deliberately no fake runnable parameter defaults.
4. Review the generated template and change set. The identity executing CloudFormation needs stack/resource creation permissions and IAM consent; the smoke operator separately needs installation-scoped S3 put/get/list/version reads, coordination PutItem/GetItem, Batch SubmitJob/DescribeJobs/ListJobs/CancelJob/TerminateJob/DescribeJobDefinitions, and read-only EC2/CloudWatch inspection. Do not give these developer permissions to a worker.

The following commands describe the concrete deployment action to approve:

```sh
aws cloudformation create-change-set \
  --region us-east-2 --stack-name blendfarm-network-smoke \
  --change-set-name initial-network-proof --change-set-type CREATE \
  --template-body file://infra/cdk.out/BlendfarmNetworkSmoke.template.json \
  --parameters file://build/smoke/parameters.json --capabilities CAPABILITY_IAM
aws cloudformation wait change-set-create-complete \
  --region us-east-2 --stack-name blendfarm-network-smoke \
  --change-set-name initial-network-proof
aws cloudformation describe-change-set \
  --region us-east-2 --stack-name blendfarm-network-smoke \
  --change-set-name initial-network-proof
aws cloudformation execute-change-set \
  --region us-east-2 --stack-name blendfarm-network-smoke \
  --change-set-name initial-network-proof
aws cloudformation wait stack-create-complete \
  --region us-east-2 --stack-name blendfarm-network-smoke
aws cloudformation describe-stacks \
  --region us-east-2 --stack-name blendfarm-network-smoke \
  > build/smoke/outputs.json
```

## Run a single bounded fixture

Choose a currently patched candidate at G01 and set `BLENDFARM_BLENDER_VERSION` to its exact version. The `4.5.3` shared protocol fixture is an example, not a current-version recommendation or a certified runtime. Generate the packed scene with that exact candidate Blender binary:

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 50 \
  --python fixtures/scenes/generate.py -- --output build/smoke/source.blend
uv run python -m tools.smoke prepare \
  --outputs build/smoke/outputs.json --scene build/smoke/source.blend \
  --profile utility --blender-version "$BLENDFARM_BLENDER_VERSION" --work-dir build/smoke/utility
uv run python -m tools.smoke run --work-dir build/smoke/utility
uv run python -m tools.smoke collect --work-dir build/smoke/utility
uv run python -m tools.smoke inventory --work-dir build/smoke/utility
```

Use the actual candidate version if the catalog changes. `prepare` uploads a source limited to 10 MiB and an immutable request version, and precreates one eligible coordination record. It never starts compute. Review `state.json` before `run`: it contains the exact queue and job-definition revision, versioned manifest pointer, checksum, stable submission name, correlation tags, one native attempt, and timeout. Worker wall-clock runtime is five minutes; Batch runtime is ten minutes. The wrapper renders exactly frame 1 at 320 × 180, 100%, eight samples, PNG, overriding the fixture's deliberately different saved values.

`run` submits one physical job with SDK retry attempts fixed at one. It records SUBMITTING before calling AWS. A lost response leaves SUBMISSION_UNKNOWN; rerunning discovers the deterministic name and verifies the queue, definition revision, pointer parameters, and correlation tags before adopting it. Zero or multiple matches stop with an actionable error; the tool does not submit again. Keep the working directory until execution settlement. Do not start simultaneous `run` processes for one prepared directory.

The polling window is 30 minutes. Timeout or Ctrl-C persists STOPPING before cancellation, checks for the queued-to-running race, terminates as needed, and waits a further five minutes. Network/API failures can leave stop intent unresolved; rerun the same directory to reconcile, and inspect AWS rather than deleting the stack. AWS runtime limits begin after startup and do not by themselves bound an unavailable queue. No smoke command automatically resubmits a failed frame or switches to On-Demand.

Before `run`, start the read-only observer in a separate terminal with the same
AWS profile and region:

```sh
uv run python -m tools.smoke observe \
  --work-dir build/smoke/utility --max-seconds 1800
```

Check that `observations/<session>/` contains its first snapshot before submitting. The observer
waits for the prepared directory's physical job ID, captures task and host evidence
while ephemeral resources exist, and stops after terminal execution and drain or
its hard deadline. It never submits, stops, retries, or verifies render outputs;
continue to run `collect` and `inventory`. Missing or failed reads remain explicitly
incomplete. ECS driver attributes are provider reports, not a runtime `nvidia-smi`
probe. Preserve snapshots and `summary.json`; a snapshot reporting complete
collection is not a milestone certification.

After the utility execution settles and capacity drains, repeat with fresh directories and `--profile cpu`, then `--profile gpu-spot`. Each command prepares only one frame. A GPU failure is a gate failure; do not disguise it with CPU. Select `--profile gpu-ondemand` only as a separately approved capability test.

## V11: individual permission-removal cases

The authorized live continuation completed these three distinct failures and one
successful recovery, as recorded in the live review. These reusable instructions
are **mutating failure injections**, not read-only readiness checks; any new run
needs fresh bounded authorization. Start only after its positive baseline passes
and drains. Run in Bash from the repository root with the same profile/region
exports as above.
Each case uses one fresh Fargate utility task, so an EC2 image cache cannot bypass
the ECR case. This proves the worker/Fargate execution-role paths only; repeating
ECR/log denial on an EC2 host requires separate GPU-run authorization, denial on
the stack's `Ec2InstanceRole` as well as `TaskExecutionRole`, and a new cold host.

First save stack membership and resolve roles from the **pinned** deployed
utility definition; never guess generated role names:

```sh
set -euo pipefail
aws cloudformation list-stack-resources --region us-east-2 \
  --stack-name blendfarm-network-smoke > build/smoke/stack-resources.json
UTILITY_DEF=$(jq -er '.Stacks[0].Outputs[] | select(.OutputKey=="UtilityDefinitionArn") | .OutputValue' build/smoke/outputs.json)
aws batch describe-job-definitions --region us-east-2 --job-definitions "$UTILITY_DEF" \
  > build/smoke/utility-definition.json
WORKER_ROLE=$(jq -er '.jobDefinitions[0].containerProperties.jobRoleArn | split("/")[-1]' build/smoke/utility-definition.json)
EXECUTION_ROLE=$(jq -er '.jobDefinitions[0].containerProperties.executionRoleArn | split("/")[-1]' build/smoke/utility-definition.json)
ACCOUNT=$(aws sts get-caller-identity --region us-east-2 --query Account --output text)
LOG_GROUP=$(jq -er '.Stacks[0].Outputs[] | select(.OutputKey=="WorkerLogGroup") | .OutputValue' build/smoke/outputs.json)
CPU_URI=$(jq -er '.Stacks[0].Outputs[] | select(.OutputKey=="CpuImageUri") | .OutputValue' build/smoke/outputs.json)
CPU_ACCOUNT=${CPU_URI%%.dkr.ecr.*}
CPU_REPOSITORY=${CPU_URI#*/}
CPU_REPOSITORY=${CPU_REPOSITORY%@sha256:*}
jq -e --arg worker "$WORKER_ROLE" --arg execution "$EXECUTION_ROLE" \
  '[.StackResourceSummaries[] | select(.ResourceType=="AWS::IAM::Role") | .PhysicalResourceId] |
   index($worker)!=null and index($execution)!=null' build/smoke/stack-resources.json
```

Run the following block once with `CASE=s3`, then after restoration/drain with
`CASE=ecr`, then with `CASE=logs`. Do not run the cases concurrently. Preparation
happens **before** the deny and does not use the worker role:

```sh
CASE=s3
WORK_DIR="build/smoke/v11-$CASE"
uv run python -m tools.smoke prepare --outputs build/smoke/outputs.json \
  --scene build/smoke/source.blend --profile utility \
  --blender-version "$BLENDFARM_BLENDER_VERSION" --work-dir "$WORK_DIR"
case "$CASE" in
  s3)
    ROLE=$WORKER_ROLE
    ACTIONS='["s3:GetObject","s3:GetObjectVersion"]'
    RESOURCE=$(jq -er '.source | "arn:aws:s3:::\(.bucket)/\(.key)"' "$WORK_DIR/request.json")
    ;;
  ecr)
    ROLE=$EXECUTION_ROLE
    ACTIONS='["ecr:BatchGetImage","ecr:GetDownloadUrlForLayer","ecr:BatchCheckLayerAvailability"]'
    RESOURCE="arn:aws:ecr:us-east-2:$CPU_ACCOUNT:repository/$CPU_REPOSITORY"
    ;;
  logs)
    ROLE=$EXECUTION_ROLE
    ACTIONS='["logs:CreateLogStream","logs:PutLogEvents"]'
    RESOURCE="arn:aws:logs:us-east-2:$ACCOUNT:log-group:$LOG_GROUP:*"
    ;;
  *) printf 'Unknown case; stop\n' >&2; exit 1 ;;
esac
aws iam list-role-policies --role-name "$ROLE" > "$WORK_DIR/role-policies-before.json"
jq -e '.PolicyNames | index("BlendfarmSmokeV11Deny")==null' "$WORK_DIR/role-policies-before.json"
jq -n --argjson actions "$ACTIONS" --arg resource "$RESOURCE" \
  '{Version:"2012-10-17",Statement:[{Sid:"SmokeV11Only",Effect:"Deny",Action:$actions,Resource:$resource}]}' \
  > "$WORK_DIR/deny-policy.json"
aws iam put-role-policy --role-name "$ROLE" --policy-name BlendfarmSmokeV11Deny \
  --policy-document "file://$WORK_DIR/deny-policy.json"
aws iam get-role-policy --role-name "$ROLE" --policy-name BlendfarmSmokeV11Deny \
  > "$WORK_DIR/deny-policy-applied.json"
```

Stop if either membership/absence check fails; never overwrite a pre-existing
policy of that name. Wait at least 60 seconds for IAM propagation, then submit
once with `uv run python -m tools.smoke run --work-dir "$WORK_DIR"`. Propagation
is eventually consistent: an unexpected success is **inconclusive**, not a passed
negative test and not permission to submit another job. The normal 30-minute
wait/cancellation reconciliation applies. Keep denial in place until the job is
terminal; if cancellation/submission remains ambiguous, reconcile the same
directory and preserve that state rather than deleting it.

Confirm provider settlement and restore the temporary deny **before** fallible
diagnostic reads. A missing summary, log read, or inventory must not bypass
restoration after the job has become terminal:

```sh
JOB_ID=$(jq -er '.jobId' "$WORK_DIR/state.json")
aws batch describe-jobs --region us-east-2 --jobs "$JOB_ID" > "$WORK_DIR/provider-final.json"
jq -e '.jobs | length==1 and (.[0].status=="FAILED" or .[0].status=="SUCCEEDED")' \
  "$WORK_DIR/provider-final.json"
aws iam delete-role-policy --role-name "$ROLE" --policy-name BlendfarmSmokeV11Deny
aws iam list-role-policies --role-name "$ROLE" > "$WORK_DIR/role-policies-restored.json"
jq -e '.PolicyNames | index("BlendfarmSmokeV11Deny")==null' "$WORK_DIR/role-policies-restored.json"
STREAM=$(jq -r '.jobs[0].container.logStreamName // empty' "$WORK_DIR/provider-final.json")
if test -n "$STREAM"; then
  aws logs get-log-events --region us-east-2 --log-group-name "$LOG_GROUP" \
    --log-stream-name "$STREAM" --start-from-head --limit 1000 \
    > "$WORK_DIR/logs-first-1000.json" 2> "$WORK_DIR/logs-read.stderr.txt" \
    || printf 'Log read failed; inspect saved stderr and provider reason\n' >&2
fi
uv run python -m tools.smoke inventory --work-dir "$WORK_DIR"
```

Stop at a missing `jobId` or nonterminal status. An absent log stream or denied
log read is evidence to preserve, not a reason to skip Batch status/attempt
reasons. The regular `collect` expects a frame manifest and can fail on these
negative cases; that is not a replacement for reading provider/log evidence.

| Case                     | Required observable evidence                                                                                                                                                                                                      |
| ------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| S3 exact source read     | Manifest/claim path and logs work, source download gets `AccessDenied`, worker reports `INCOMPATIBLE_RUNTIME`, no successful frame. Only the source key is denied so attempt-summary upload remains permitted.                    |
| ECR repository read      | Fresh task cannot pull the exact pinned CPU image; provider reason identifies image-pull/authorization failure, not unavailable GPU capacity. No worker frame/claim is expected before startup.                                   |
| CloudWatch stream/events | Provider startup/log-driver authorization reason or demonstrable log-delivery denial; missing logs alone is not a successful diagnosis. If a frame succeeds without required logs, record a gate failure, not network resilience. |
| All cases                | One physical submission, one native attempt, no replacement job/On-Demand fallback, bounded settlement, then drained ENIs/public IPs and no runaway launches.                                                                     |

Record raw reasons as returned rather than pinning an AWS error-message spelling.
For the S3 case only, read the exact version of the attempt summary using the
operator's role (not the denied worker role). A missing summary is missing
diagnostic evidence; do not fabricate a worker outcome:

```sh
BUCKET=$(jq -er '.source.bucket' "$WORK_DIR/request.json")
PREFIX=$(jq -er --arg job "$JOB_ID" \
  '"installations/\(.installationId)/attempts/\(.runId)/\(.taskId)/\(.attempt)/\($job)/"' \
  "$WORK_DIR/request.json")
aws s3api list-object-versions --region us-east-2 --bucket "$BUCKET" --prefix "$PREFIX" \
  > "$WORK_DIR/s3-versions.json"
SUMMARY_KEY=$(jq -er '[.Versions[]? | select(.IsLatest and (.Key | endswith("/manifests/task-summary.json")))] |
  if length==1 then .[0].Key else error("Expected one attempt summary") end' "$WORK_DIR/s3-versions.json")
SUMMARY_VERSION=$(jq -er --arg key "$SUMMARY_KEY" \
  '.Versions[] | select(.IsLatest and .Key==$key) | .VersionId' "$WORK_DIR/s3-versions.json")
aws s3api get-object --region us-east-2 --bucket "$BUCKET" --key "$SUMMARY_KEY" \
  --version-id "$SUMMARY_VERSION" "$WORK_DIR/task-summary.json" \
  > "$WORK_DIR/task-summary-response.json"
```

The summary is auxiliary evidence, not a successful frame. Access was restored
immediately after terminal settlement above. Capture a new inventory before the
next case:

```sh
uv run python -m tools.smoke inventory --work-dir "$WORK_DIR"
```

If interrupted, preserve `CASE`, `ROLE`, work directory, and policy evidence;
reconcile/cancel the recorded job and perform the same exact restoration. Never
leave a temporary deny silently in place. Before the final recovery submission,
check **both** affected roles; a fresh source key would not detect an old
source-specific deny:

```sh
for CHECK_ROLE in "$WORKER_ROLE" "$EXECUTION_ROLE"; do
  aws iam list-role-policies --role-name "$CHECK_ROLE" \
    > "build/smoke/role-$CHECK_ROLE-final.json"
  jq -e '.PolicyNames | index("BlendfarmSmokeV11Deny")==null' \
    "build/smoke/role-$CHECK_ROLE-final.json"
done
```

After all three cases, wait for IAM propagation and use a new
`build/smoke/v11-restored` directory to prepare/run/collect one utility frame
with no deny. Its successful artifact/log/claim evidence and final drain close
the recovery check. Further retries require fresh approval.

## Evidence and teardown

`collect` independently queries the provider, checks its job identity, pinned definition/image and manifest parameters/correlation tags, then checks the winning coordination identity, frame/request identity, actual CPU or OptiX backend, artifact prefix, exact S3 version/checksum/length, PNG dimensions and complete pixel decoding, and reads up to 1,000 initial log events. It saves `frame-000001.png`, `frame-manifest.json`, and bounded log evidence beside `batch-job.json`. Artifacts from running or failed executions are labelled partial evidence; only Batch SUCCEEDED is labelled a successful one-frame execution. These are worker output observations, not canonical application commits; the application reducer belongs to later milestones.

Capture `inventory` while the job is STARTING/RUNNING as well as after it drains. The snapshot includes subnet public-IP behavior, routing, gateway endpoints, security groups, ENIs, EC2 instances, NAT inventory, active jobs, and the names of retained data resources. It fails instead of silently truncating a multi-page inventory. During-run evidence is necessary: Fargate ENIs and ephemeral addresses may disappear before collection after success.

Manually record the exact image bytes/digest, uncached cold pull, instance/task public addresses, ECS registration, image-pull start/end, first RUNNING time, render/upload durations, terminal time, and final drain time. Verify the provider job's image/revision, driver version, GPU visibility, selected backend, CloudWatch delivery, DynamoDB claim/heartbeat, and S3 source/output access. Read-only inventory does not measure all these automatically. Run the documented permission-removal failure cases before claiming network resilience.

V20 can pass only after all three queues contain no active jobs, no submission/stop ambiguity remains, EC2 instances have terminated, task ENIs and their public addresses are gone, and no paid network resource appeared. Preserve the snapshots and template/image checksums in the milestone evidence report.

Only after confirming settlement and obtaining cleanup authorization, delete the
dedicated stack by its immutable ARN from the saved deployment output. Recheck
account, installation and physical-resource bindings against that saved record;
do not adopt a new stack merely because its name matches.

```sh
STACK_ARN=$(jq -er '.Stacks[0].StackId' build/smoke/outputs.json)
aws cloudformation delete-stack --region us-east-2 --stack-name "$STACK_ARN"
aws cloudformation wait stack-delete-complete --region us-east-2 --stack-name "$STACK_ARN"
```

S3 data versions, the coordination table, and worker logs have Retain policies. Record these exact names from `inventory.json` and account for their continuing storage charges. Preserve evidence first; explicit deletion of the retained bucket versions/table/log group is a separate cleanup action. Do not assume stack deletion purges retained data, or delete resources by a broad name-prefix search. Recheck the VPC resource inventory and running compute after deletion; preserve any failure reason rather than declaring a clean teardown.

The live test showed that Retain can remove the bucket's reserved CloudFormation
tags. Reconcile against the archived immutable stack binding, unchanged custom
installation/purpose tags and exact preserved object-version identities; a bucket
name alone is not ownership proof. Preserve table creation/ARN/items and complete
log streams too. Typed absence or successful exact empty inventories establish
cleanup; an authorization/network error does not. Record inactive or one-shot
historical provider records separately from live/billable resources.

Sources checked for this implementation: [Batch EC2 image types](https://docs.aws.amazon.com/batch/latest/APIReference/API_Ec2Configuration.html), [compute resource allocation and ceilings](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-batch-computeenvironment-computeresources.html), [Fargate job definitions](https://docs.aws.amazon.com/batch/latest/userguide/fargate-job-definitions.html), and [public-IP job networking](https://docs.aws.amazon.com/batch/latest/APIReference/API_NetworkConfiguration.html). Source descriptions do not substitute for the live G01–G04/V20 gates.
