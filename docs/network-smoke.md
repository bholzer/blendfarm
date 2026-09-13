# M01: worker and network proof

This is a developer validation stack, not the finished installer or application. Local synthesis and assertions are available. No AWS resources, container images, AMI certification, successful Blender render, startup measurements, or drain evidence were created in this implementation session. M01 remains open until the procedure below succeeds for the exact published image digests and GPU AMI.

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

## Prepare an authorized AWS run

Run these steps only after the user authorizes the dedicated billable test and its cleanup. Default region is `us-east-2`; do not use an existing application stack. The utility profile exercises the utility resource/network path using a render; it does not implement the later INSPECT task. The baseline check is one utility frame, one CPU frame, and one GPU Spot frame, sequentially. On-Demand GPU is a separate explicit test, never an automatic fallback.

1. Build and publish candidate CPU/GPU images using the worker image instructions. Record the immutable image digests, Blender version, base-image provenance, and publisher repository policies. Images must be in `us-east-2`; cross-account pull access is an unresolved G03 test until verified from the installation account.
2. Select the exact x86 AL2023 NVIDIA AMI and record its owner, root device, driver version, and supported instance type. The stack assumes the ECS AL2023 root device `/dev/xvda`; verify it before deployment. Check GPU/Fargate quotas and capacity availability. No automatic quota request or compute expansion is performed.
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

After the utility execution settles and capacity drains, repeat with fresh directories and `--profile cpu`, then `--profile gpu-spot`. Each command prepares only one frame. A GPU failure is a gate failure; do not disguise it with CPU. Select `--profile gpu-ondemand` only as a separately approved capability test.

## Evidence and teardown

`collect` independently queries the provider, checks its job identity, pinned definition/image and manifest parameters/correlation tags, then checks the winning coordination identity, frame/request identity, actual CPU or OptiX backend, artifact prefix, exact S3 version/checksum/length, PNG dimensions and complete pixel decoding, and reads up to 1,000 initial log events. It saves `frame-000001.png`, `frame-manifest.json`, and bounded log evidence beside `batch-job.json`. Artifacts from running or failed executions are labelled partial evidence; only Batch SUCCEEDED is labelled a successful one-frame execution. These are worker output observations, not canonical application commits; the application reducer belongs to later milestones.

Capture `inventory` while the job is STARTING/RUNNING as well as after it drains. The snapshot includes subnet public-IP behavior, routing, gateway endpoints, security groups, ENIs, EC2 instances, NAT inventory, active jobs, and the names of retained data resources. It fails instead of silently truncating a multi-page inventory. During-run evidence is necessary: Fargate ENIs and ephemeral addresses may disappear before collection after success.

Manually record the exact image bytes/digest, uncached cold pull, instance/task public addresses, ECS registration, image-pull start/end, first RUNNING time, render/upload durations, terminal time, and final drain time. Verify the provider job's image/revision, driver version, GPU visibility, selected backend, CloudWatch delivery, DynamoDB claim/heartbeat, and S3 source/output access. Read-only inventory does not measure all these automatically. Run the documented permission-removal failure cases before claiming network resilience.

V20 can pass only after all three queues contain no active jobs, no submission/stop ambiguity remains, EC2 instances have terminated, task ENIs and their public addresses are gone, and no paid network resource appeared. Preserve the snapshots and template/image checksums in the milestone evidence report.

Only after confirming settlement and obtaining cleanup authorization, delete the dedicated stack:

```sh
aws cloudformation delete-stack --region us-east-2 --stack-name blendfarm-network-smoke
aws cloudformation wait stack-delete-complete --region us-east-2 --stack-name blendfarm-network-smoke
```

S3 data versions, the coordination table, and worker logs have Retain policies. Record these exact names from `inventory.json` and account for their continuing storage charges. Preserve evidence first; explicit deletion of the retained bucket versions/table/log group is a separate cleanup action. Do not assume stack deletion purges retained data, or delete resources by a broad name-prefix search. Recheck the VPC resource inventory and running compute after deletion; preserve any failure reason rather than declaring a clean teardown.

Sources checked for this implementation: [Batch EC2 image types](https://docs.aws.amazon.com/batch/latest/APIReference/API_Ec2Configuration.html), [compute resource allocation and ceilings](https://docs.aws.amazon.com/AWSCloudFormation/latest/TemplateReference/aws-properties-batch-computeenvironment-computeresources.html), [Fargate job definitions](https://docs.aws.amazon.com/batch/latest/userguide/fargate-job-definitions.html), and [public-IP job networking](https://docs.aws.amazon.com/batch/latest/APIReference/API_NetworkConfiguration.html). Source descriptions do not substitute for the live G01–G04/V20 gates.
