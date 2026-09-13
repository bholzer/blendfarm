# Blendfarm Rebuild Implementation Plan

Version 1.0  
Prepared for Brennan Holzer and subsequent implementation sessions  
Planning date 13 September 2026  
Repository [bholzer/blendfarm](https://github.com/bholzer/blendfarm)  
Reviewed baseline main at d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6

**Contents**

- [1 Purpose and how to use this document](#1-purpose-and-how-to-use-this-document)
- [2 Core tenets and acceptance conditions](#2-core-tenets-and-acceptance-conditions)
- [3 Product boundary and first release scope](#3-product-boundary-and-first-release-scope)
- [4 Legacy project assessment and reuse policy](#4-legacy-project-assessment-and-reuse-policy)
- [5 Architecture decisions](#5-architecture-decisions)
- [6 Network specification](#6-network-specification)
- [7 User experience and application screens](#7-user-experience-and-application-screens)
- [8 Authentication and authorization](#8-authentication-and-authorization)
- [9 Asset and upload lifecycle](#9-asset-and-upload-lifecycle)
- [10 Job configuration and profiles](#10-job-configuration-and-profiles)
- [11 Persistent records and access patterns](#11-persistent-records-and-access-patterns)
- [12 State machines and invariants](#12-state-machines-and-invariants)
- [13 Durable command and event processing](#13-durable-command-and-event-processing)
- [14 Planning and admission](#14-planning-and-admission)
- [15 Batch submission and ambiguous outcomes](#15-batch-submission-and-ambiguous-outcomes)
- [16 Worker specification](#16-worker-specification)
- [17 Artifact publication and frame commits](#17-artifact-publication-and-frame-commits)
- [18 Retry recovery and failure policy](#18-retry-recovery-and-failure-policy)
- [19 API contract](#19-api-contract)
- [20 Results and archive handling](#20-results-and-archive-handling)
- [21 IAM and execution security](#21-iam-and-execution-security)
- [22 Deployment packaging and installation](#22-deployment-packaging-and-installation)
- [23 Retention deletion and backups](#23-retention-deletion-and-backups)
- [24 Operations and diagnostics](#24-operations-and-diagnostics)
- [25 Code organization and development workflow](#25-code-organization-and-development-workflow)
- [26 Validation strategy](#26-validation-strategy)
- [27 Implementation milestones](#27-implementation-milestones)
- [28 Upgrade and release process](#28-upgrade-and-release-process)
- [29 Instructions for subsequent implementation sessions](#29-instructions-for-subsequent-implementation-sessions)
- [30 Validation gates and unresolved choices](#30-validation-gates-and-unresolved-choices)
- [31 Final acceptance checklist](#31-final-acceptance-checklist)
- [32 Reference notes](#32-reference-notes)

## 1 Purpose and how to use this document

Build a self-hosted Blender render farm that is easy to install, inexpensive when unused, configurable for performance and cost, and simple to operate. Use a static web application, a serverless control application, S3 storage, and AWS Batch workers that disappear when work finishes. The default worker network must have no NAT gateway and no paid interface endpoints.

This document is the implementation contract and delivery plan. It covers product behavior, infrastructure, persistent records, APIs, worker protocols, failure recovery, operating procedures, release distribution, and acceptance tests. It is intended to be sufficient context for an implementation session that has never seen the preceding conversation.

The user approved the architectural direction and requested this plan. This planning work has not deployed AWS resources, changed the repository, benchmarked Blender, or verified a live render. Proposed defaults below are product decisions, not measured performance claims. Sections labelled validation gates identify what must be proved before release.

Use MUST for a required invariant, SHOULD for a preferred implementation, and MAY for an optional feature. The first implementation session should copy this file into docs/implementation-plan.md, create docs/progress.md, and reference the decision and milestone identifiers in commits and pull requests. Preserve the legacy application until the replacement passes the end-to-end acceptance gates.

Read sections 2 through 7 first. Then implement milestones in section 27 in dependency order. Sections 8 through 23 define contracts that must remain consistent across those milestones. Record any consequential departure in docs/decisions with its impact on all four tenets. Subsequent user instructions supersede this plan.

## 2 Core tenets and acceptance conditions

| ID | Tenet | Required consequence | Evidence required before release |
|---|---|---|---|
| T1 | Easy setup with little work | A normal installer supplies an AWS region, installation name, owner email, and capacity preset. Infrastructure and default profiles are created automatically. | Fresh-account installation from published artifacts without building containers or installing a development toolchain. |
| T2 | Cheapest practical idle operation | No persistent application server, database server, broker, NAT gateway, paid interface endpoint, load balancer, or minimum render capacity in the default installation. | Template assertions plus inventory after the farm drains. Retained storage and small background service requests are itemized separately. |
| T3 | Configurable performance and cost | Profiles expose validated CPU, RAM, GPU, Spot, frame grouping, concurrency, timeout, retry, and retention choices. Expensive fallback requires an explicit policy. | Profile validation, measured workload comparisons, working ceilings, and visible effective settings for each job. |
| T4 | Simple operation | Managed scheduling, automatic recovery, direct explanations of stalled work, versioned upgrades, useful logs, and explicit cleanup. | Recovery and upgrade drills performed through documented workflows without routine SSH or manual database editing. |

These tenets apply together. A configuration that saves a few cents but requires users to maintain a proxy, network appliance, Kubernetes cluster, or custom scheduler for machines is not the default. A convenient feature that silently adds a monthly infrastructure floor is also not the default.

The cost objective is near-zero idle application compute and zero fixed worker-network cost. It is not a promise that a nonempty installation has a zero-dollar bill. S3 files, container images, DynamoDB data and backups, logs, API requests, queue polling, and periodic reconciliation can still incur charges. No free-tier credit is required to justify the architecture.

## 3 Product boundary and first release scope

### 3.1 Deployment and trust model

The first supported release is one AWS account, one region, one installation owner, and that owner's trusted scenes. There is no public registration. Cognito supplies the owner account and recovery flow. The owner can use all projects and profiles in that installation.

This single-owner starting scope is a planning decision to make installation and job execution tractable. The data model carries owner identity and installation identity so that trusted-team access can be added later. Commercial multi-tenancy and execution of adversarial tenants on a shared worker host are outside this release. Container execution and disabled Blender auto-run do not establish a hostile-code isolation boundary.

An installation is identified by a generated stable installationId, not by email or a human-readable name. Its resources are tagged and namespaced with that ID. Multiple installations in one account must not collide or share write permissions.

### 3.2 Required first release features

1. Install, sign in, verify connectivity, and submit the bundled sample scene.
2. Create, rename, list, archive, and delete projects through a deliberate cleanup workflow.
3. Upload a packed .blend file or a documented scene ZIP with external dependencies.
4. Resume multipart uploads and recover from interrupted browser sessions.
5. Select a supported Blender version and compute profile.
6. Set a frame interval, step, resolution override, Cycles device, samples, and output format.
7. Validate the scene in an isolated Batch task before distributing frames.
8. Render CPU or NVIDIA GPU tasks with configurable frame grouping.
9. Show confirmed frame progress, task phases, retries, errors, and downloadable outputs.
10. Cancel a job, stop the farm, retry missing frames, and preserve completed work.
11. Download individual artifacts and request a bounded archive of selected results.
12. Show effective cost controls, estimated usage, retention deadlines, and health.
13. Upgrade from a published release while preserving data and active-job compatibility.

Initial format support: PNG and single-file OpenEXR output, including multilayer EXR only after a fixture proves it. Initial render engine: Cycles. GPU backends: tested OptiX with an explicitly allowed CUDA fallback. CPU rendering must work without a GPU. Pin exact supported Blender versions in a release compatibility catalog.

### 3.3 Explicitly deferred features

Eevee, arbitrary Blender versions, arbitrary container images, AMD GPU and ARM workers, tile distribution within one frame, distributed simulations, automatic unbaked physics evaluation across machines, custom executable add-ons uploaded through the UI, interactive sessions, video encoding, arbitrary compositor output trees, multi-region routing, provider selection, local worker agents, enterprise RBAC, billing customers, and strict hostile-tenant isolation are deferred.

A narrow compute-provider interface is useful internally. A plugin ecosystem and generic infrastructure administration UI are not needed to implement the first release.

## 4 Legacy project assessment and reuse policy

The reviewed repository contains Rails 8, SQLite, Devise, Hotwire, Tailwind, Active Storage, Solid Queue, and a partial AWS Batch administration application. Projects and uploads exist. Production storage is configured locally. Terraform creates portions of IAM, ECR, EFS, and S3 but does not constitute a complete install. The checked-in Kamal deployment is a placeholder.

The render workflow is incomplete: a Job model and routes exist, but the reviewed tree has no jobs controller or jobs table. Rendering is a separate Python wrapper and Blender image build system. Some advertised settings are not connected correctly, including Fargate Spot serialization and resolution overrides. The renderer assumes GPU setup. Existing tests and CI are not evidence that the new render lifecycle works.

Sources: [design](https://github.com/bholzer/blendfarm/blob/d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6/DESIGN.md), [production settings](https://github.com/bholzer/blendfarm/blob/d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6/config/environments/production.rb), [schema](https://github.com/bholzer/blendfarm/blob/d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6/db/structure.sql), [renderer](https://github.com/bholzer/blendfarm/blob/d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6/docker/scripts/render.py), [Terraform](https://github.com/bholzer/blendfarm/blob/d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6/infra/main.tf).

Reuse the domain vocabulary, useful interface ideas, and renderer/build scripts as references. Rewrite contracts and state management deliberately. Do not copy the legacy resource lifecycle abstraction into the runtime or preserve its broad S3/EFS permissions. Do not assume there are production users or production data to migrate; establish that separately before destructive cutover work.

## 5 Architecture decisions

| ID | Decision | Reason and implication |
|---|---|---|
| A01 | AWS-first self-hosted installation | One account and identity boundary; no second cloud account needed for normal installation. |
| A02 | TypeScript for web, backend, and infrastructure; Python for workers | Shared web/API contracts, familiar AWS libraries, and direct Blender integration. |
| A03 | React with Vite static build | No frontend server, SSR service, or persistent UI process. |
| A04 | API Gateway HTTP API and standard on-demand Lambda | No application host or provisioned concurrency. Lambda functions are not attached to the worker VPC. |
| A05 | Cognito authorization code flow with PKCE | Managed authentication; no client secret in the browser; no public sign-up. |
| A06 | DynamoDB on-demand | Durable application and work state without a database host. Model access patterns before writing repositories. |
| A07 | S3 for immutable input versions, worker manifests, and outputs | Large bytes travel directly between clients, S3, and workers. |
| A08 | AWS Batch handles machine provisioning and execution | Application schedules logical work; Batch schedules and provisions compute. |
| A09 | Separate Fargate utility, GPU Spot, and GPU On-Demand queues | Explicit platform compatibility and fallback; no hidden change in purchase model. |
| A10 | Public worker subnets plus free gateway endpoints | No NAT gateway or paid endpoints in the default network. |
| A11 | SQS Standard commands and events, with dead-letter queues | Durable buffering; duplicate deliveries handled in application state. |
| A12 | Five-minute reconciliation and daily maintenance | Detect missed signals without persistent workers or per-job schedules. Small metered idle requests are accepted. |
| A13 | CloudFormation distribution generated with AWS CDK | Developers use CDK; end users consume published templates and images. |
| A14 | One repository and shared backend modules | Lambda entry points are execution boundaries, not separate product microservices. |
| A15 | Application-owned logical retries; Batch retry attempts set to one | One retry budget and attempt model. Multiple automatic retry systems must not multiply render work. |
| A16 | Infrastructure ownership remains with CloudFormation | Runtime profiles select provisioned capabilities; runtime code does not create or edit fleets, subnets, queues, or roles. |
| A17 | No guaranteed hard dollar budget | Concurrency and time limits are enforced; price and billing estimates are disclosed as estimates. |
| A18 | Immutable job configuration and output selection | Reproducible retries; late events cannot silently replace accepted results. |

AWS Batch has no additional service charge; the underlying resources are billed. DynamoDB on-demand charges by requests and storage. These properties support T2, while retaining files and scheduled work still has a cost. [Batch pricing](https://aws.amazon.com/batch/pricing/), [DynamoDB pricing](https://aws.amazon.com/dynamodb/pricing/).

### 5.1 Main execution boundaries

The API Lambda handles authenticated UI requests. The command Lambda handles bounded planning, submission, cancellation, retry, archive, and deletion commands. The event Lambda applies Batch and S3 observations. The reconciler Lambda repairs incomplete transitions using the same domain services. The maintenance Lambda performs bounded expiry and orphan cleanup. A deployment-only Lambda publishes frontend configuration and performs idempotent installation bootstrap.

Each entry point has its own IAM role. Share validation, storage repositories, state transition functions, and provider adapters. Do not use one unrestricted role for every function.

Use S3 notifications for recognized manifest prefixes and Batch state-change events for the installation queues. Route both to the event queue, with separate source envelopes decoded into internal events. EventBridge routes Batch events; S3 can deliver directly to SQS Standard. Prevent event recursion by excluding derived preview, archive, and control prefixes unless explicitly required.

### 5.2 Normal render flow

1. Browser uploads an immutable scene source directly to S3.
2. API creates a durable job intent with an idempotency key and returns the job ID.
3. A command launches a preflight task on the Fargate utility queue.
4. Preflight validates the package and extracts scene metadata without rendering the full animation.
5. The planner freezes effective settings and creates deterministic frame tasks in bounded pages.
6. Admission selects a bounded number of ready tasks and submits individual Batch jobs.
7. Each worker claims its logical attempt, downloads input, renders assigned frames, and uploads completed artifacts and manifests.
8. The event reducer validates manifests and commits canonical frame records.
9. Confirmed terminal Batch observations release admission slots. More tasks are dispatched.
10. After all required frames and executions settle, the application creates the job output manifest and marks the job complete.
11. Batch drains capacity to zero. Storage remains according to retention policy.

No Lambda waits for a render to complete. No application process polls a worker over a private port.

## 6 Network specification

### 6.1 Default topology

Create a dedicated IPv4 VPC with two public subnets in distinct supported availability zones. A third subnet may be selected by the release preset for capacity diversity. Enable AWS DNS resolution and hostnames. Attach an internet gateway. Associate every worker route table with an S3 gateway endpoint and a DynamoDB gateway endpoint.

The DynamoDB endpoint is a small refinement to the earlier network sketch: workers use a narrowly scoped claim/heartbeat table described in section 11.4. This adds no paid interface endpoint and avoids creating a worker callback service. The endpoint carries only worker coordination traffic; control Lambdas continue to use service endpoints outside this VPC. [DynamoDB gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html).

EC2 compute environments use auto-assigned public IPv4 addresses. The launch template must not override subnet behavior by disabling public addressing. Fargate job definitions explicitly enable public IP assignment. Use ephemeral addresses, not reserved Elastic IPs.

| Destination | Protocol | Path | Required by |
|---|---|---|---|
| ECS registration, agent, and telemetry endpoints | TLS TCP 443 | Internet gateway | EC2 worker host |
| Regional ECR API and registry | TLS TCP 443 | Internet gateway | EC2 host or Fargate runtime |
| Regional S3 storage and ECR layers | TLS TCP 443 | S3 gateway endpoint | All workers |
| DynamoDB coordination table | TLS TCP 443 | DynamoDB gateway endpoint | Worker wrapper |
| CloudWatch Logs | TLS TCP 443 | Internet gateway | Logging driver |
| Amazon DNS resolver | AWS resolver traffic | VPC-local service | Host and container |
| IMDS and ECS credential/metadata endpoints | Local metadata protocol | Link-local/host services | AWS runtime and SDK credentials |
| Amazon Time Sync | Local time service | Link-local service | Host |
| Systems Manager | TLS TCP 443 | Internet gateway, only when enabled | Optional diagnostics |
| Package repositories and external assets | None required at render time | Dependencies packaged in release or scene | Build pipeline handles these |

The dedicated worker security group has no inbound rules. It allows outbound TCP 443. AWS-provided DNS, DHCP, metadata, and time traffic have special treatment and are not ordinary public egress rules. Do not claim that the security group restricts metadata access. Configure IMDS and worker roles separately. Keep default network ACL behavior initially; do not break reply traffic with unnecessary stateless filtering.

Single-node frame jobs require no self-referencing security-group ingress rule. EFS would require additional private mount traffic and security groups, so it is deferred. No load balancer or private service discovery is required.

An EC2 public address enables outbound internet access through an internet gateway. Generic ECS awsvpc tasks do not inherit that address; do not change Batch-generated networking assumptions without repeating the cold-start network gate. Fargate uses its own task public address. [ECS networking](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/networking-outbound.html), [Batch network configuration](https://docs.aws.amazon.com/batch/latest/APIReference/API_NetworkConfiguration.html).

### 6.2 Control application networking

Do not set VpcConfig on API, command, event, reconciliation, maintenance, or deployment helper Lambdas in the default template. They use AWS-managed connectivity for service API calls. A Lambda attached to a public subnet does not gain public internet connectivity merely because that subnet has an internet gateway. [Lambda networking](https://docs.aws.amazon.com/lambda/latest/dg/configuration-vpc-internet.html).

The browser reaches CloudFront, Cognito, API Gateway, and presigned S3 URLs over HTTPS. Buckets remain private with Block Public Access enabled. CloudFront uses origin access control for frontend assets. Direct uploads use a dedicated data bucket CORS policy permitting only the deployed frontend origin and documented development origins in development stacks.

Do not apply an unconditional bucket deny for requests outside a VPC endpoint: that would also block browser uploads, downloads, and non-VPC application Lambdas. Restrict principals, object prefixes, TLS, and authorization appropriately for each access path. [S3 gateway endpoints and policies](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html).

### 6.3 Endpoint policy and region details

The S3 endpoint must allow required data-bucket operations and ECR layer downloads from the regional ECR layer bucket. Restricting the endpoint only to application buckets can break ECR pulls. Store worker images and scenes in the installation region. Avoid runtime cross-region reads and cross-region ECR dependencies. [ECR networking](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html).

The DynamoDB gateway endpoint policy permits only the installation coordination table and necessary actions. IAM remains responsible for identity-specific authorization. A gateway endpoint is a route; it does not bypass IAM.

Use default regional service endpoints for the IPv4 baseline. ECS discovers agent endpoints dynamically, so do not maintain static service IP allowlists. If outbound domain filtering becomes a requirement, treat it as an advanced architecture with an explicit cost and maintenance assessment.

### 6.4 Network alternatives

Private endpoint mode is a later opt-in deployment profile. A typical EC2 baseline needs ECS, ECS agent, ECS telemetry, ECR API, ECR registry, and CloudWatch Logs interface endpoints plus free S3 and DynamoDB gateway endpoints. Optional direct Batch, STS, Secrets Manager, or Systems Manager calls may need additional endpoints. Fargate does not need the three ECS endpoints. Inventory actual SDK calls rather than installing every endpoint by default. [Batch endpoint considerations](https://docs.aws.amazon.com/batch/latest/userguide/vpc-endpoint-considerations.html).

IPv6 egress is a later validation experiment. A dual-stack subnet with private IPv4 plus IPv6 internet egress is different from an IPv6-only subnet. AWS currently lists Batch dual-stack support without IPv6-only support. Validate ECS agent registration, ECR authentication and image layers, logs, and SDK endpoint selection for the exact AMI before advertising a configuration with no public IPv4. Do not introduce NAT64 to conceal an IPv4 dependency while calling the deployment NAT-free. [AWS IPv6 support](https://docs.aws.amazon.com/vpc/latest/userguide/aws-ipv6-support.html), [ECR IPv6 endpoints](https://docs.aws.amazon.com/AmazonECR/latest/userguide/ecr-requests.html).

NAT instances, automatic creation/deletion of NAT gateways per job, and always-running egress proxies are not first-release solutions.

### 6.5 Cost evidence

An internet gateway and S3 gateway endpoint have no hourly charge. At the published public-IPv4 rate of $0.005 per address-hour, 100 total EC2 worker-instance-hours add $0.50 in address charges. Auto-assigned addresses must disappear with terminated instances. A NAT gateway at the Ohio example rate of $0.045/hour plus one public IPv4 would cost approximately $36.50 over 730 hours before data processing.

Six interface endpoints at an illustrative $0.01 per endpoint-AZ-hour cost $43.80 per AZ over 730 hours. Additional AZs multiply that endpoint cost. These are comparison examples, not future price guarantees or the total application bill. Recheck region-specific pricing at release. [VPC pricing](https://aws.amazon.com/vpc/pricing/), [PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/), [internet gateway pricing](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_Internet_Gateway.html).

## 7 User experience and application screens

### 7.1 First run

The installation output provides an application URL, release version, and a link to troubleshooting. The owner signs in with the invited account and completes Cognito's password setup. Do not expose AWS credentials in the application.

The first-run screen shows installation region, enabled profiles, configured capacity, retention defaults, and connectivity checks. Read-only checks run first. A clearly priced sample-render action starts a tiny included scene and exercises the actual worker path. Uploading a file alone must not start paid validation or rendering.

Failures explain the next action: missing GPU quota, no Spot capacity, IAM denial, unsupported image, failed image pull, input unavailable, or application configuration mismatch. Provide the relevant AWS console deep link in an expandable diagnostic panel.

### 7.2 Navigation and screens

| Screen | Main content and actions |
|---|---|
| Dashboard | Active jobs, recent jobs, farm admission status, actionable errors, and a small usage summary |
| Projects | List/create/archive projects and show retained storage |
| Project detail | Scene versions, jobs, upload progress, and new-render action |
| New render | Source version, supported Blender version, profile, frames, overrides, limits, and confirmation |
| Job detail | Confirmed frames, task phases, retry history, elapsed times, estimates, outputs, and cancel/retry actions |
| Results | Paginated frame grid, original downloads, manifest download, and archive preparation |
| Profiles | Friendly defaults and advanced validated resource/runtime settings |
| Settings | Retention, admission limits, installation version, update information, and stop-farm action |
| Diagnostics | Queue/compute health, actionable failure details, log links, and redacted support export |

The normal flow is choose scene, choose profile, choose frames, render. AWS queue names, AMI IDs, ARNs, security groups, and raw JSON belong in diagnostics or advanced administration, not in the normal render form.

### 7.3 Form behavior

Default render settings inherit the scene. Overrides must be visibly distinguished from inherited values. An omitted value means inherit; it never means zero. Preflight resolves the effective scene name, frame interval, dimensions, samples, format, and compatibility. If preflight discovers a requirement that would expand cost beyond the confirmed plan, stop with an actionable validation result rather than silently increasing resources.

Show Spot interruption behavior and the selected fallback policy before submission. Default fallback is disabled. Show maximum runtime, retry count, admitted task count, and output retention. Estimates may be unavailable before a sample is measured; display that honestly.

Initial v1 supports positive integral frame numbers, inclusive start/end, and positive integral step. A scene using negative frames receives a clear unsupported-range message. End must be at least start. User-selected frames outside scene defaults can be supported only through an explicit override validated against the version adapter.

### 7.4 Progress and refresh

The primary progress number is canonical completed frames divided by expected frames. Batch RUNNING is not frame completion. Display uploading, validating, waiting for capacity, starting, rendering, saving results, retrying, and stopping as distinct explanatory phases.

Poll active visible pages at approximately 5 seconds with jitter, back off to 15 seconds when unchanged, and suspend polling in hidden tabs. Terminal pages fetch once unless refreshed. Paginate tasks, frames, logs, and projects. No WebSocket service is required.

ETA is labelled an estimate and based on measured matching tasks, accounting for current concurrency. Do not extrapolate a reliable ETA from a single unusually simple frame. Show the evidence sample size or omit the estimate.

### 7.5 Empty and error states

Every asynchronous action returns a durable resource ID and a page that remains useful after refresh. A failed upload can resume. A failed preflight can be retried after configuration correction. A partial render exposes successful frames and offers retry missing frames. A cancellation continues to show stopping until live executions are accounted for.

Error text must identify whether the user should change the scene, choose resources, wait for capacity, or repair installation configuration. Preserve a stable error code for diagnostics without showing a stack trace as the main explanation.

## 8 Authentication and authorization

Use a Cognito user pool with public sign-up disabled and an application client without a secret. Use authorization code flow with PKCE and a maintained OIDC client. Use the CloudFront default domain in callback/logout URLs so users need no DNS or certificate setup.

API Gateway validates JWT issuer, audience/client identity, signature, expiry, and a custom API scope. The backend also verifies the configured installation owner's Cognito subject and resource ownership. Do not use email as the authorization key or accept a subject supplied in a request body. Reject ID tokens where access tokens are required. [HTTP API JWT authorization](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html).

Bootstrap the owner account through deployment resources or an idempotent deployment helper. Record the resolved Cognito subject in installation state using an administrative lookup. Do not make the first unauthenticated visitor the owner. An interrupted bootstrap must be safely repeatable.

Use HTTPS, a restrictive content security policy, escaped filenames/log lines, and a maintained token-handling library. Tokens and presigned URLs must not appear in logs, analytics, or support exports. Use short-lived access tokens and a documented refresh/logout flow. The client stores only what its chosen authentication library needs; the implementation must document persistence and XSS implications.

All reads and writes go through scoped repositories. Even in v1, authorization tests must attempt foreign installation/project IDs and verify denial. Public health responses contain no queue names, user email, account ID, or internal errors.

Adding trusted-team membership is a separate milestone after v1. It requires project access rules, API tests, worker trust review, and a decision about shared execution credentials.

## 9 Asset and upload lifecycle

### 9.1 Accepted scene packages

Accept a packed .blend file or a ZIP containing one selected entry .blend and its dependencies. A ZIP may contain a root blendfarm-scene.json declaring schemaVersion, entryFile, optional expectedBlenderVersion, and optional dependency inventory. Without that manifest, preflight may auto-select exactly one .blend; multiple candidates require the user to choose.

Reject absolute paths, parent traversal, symlinks, path collisions, device files, excessive nesting, and files that escape the extraction root. Enforce compressed size, expanded size, file count, and scratch-space limits during extraction, not just from archive metadata.

Treat source packages as immutable. Store S3 object version, observed bytes, checksum algorithm/value, original filename, and content type. A new upload creates a new asset/version; it never overwrites a job's source pointer.

Preflight checks linked files, packed resources, fonts, image sequences, and referenced caches within supported Blender inspection capabilities. It must report unsupported or unresolved references. Passing inspection does not prove all arbitrary Blender add-on behavior; the supported scene contract excludes executable custom add-ons and unbaked simulations.

### 9.2 Multipart protocol

1. API validates owner, project, filename, declared bytes, and configured limits.
2. Create an upload record and a unique S3 key; initiate multipart upload through the API role.
3. Return an upload ID and presigned part URLs in bounded batches.
4. Browser uploads a small number of parts concurrently, records part numbers, ETags, and checksums, and can refresh expired URLs.
5. Browser persists upload metadata locally; after reload the user may need to reselect the local file. Compare file size and a documented fingerprint before resuming.
6. Completion API checks the uploaded-part inventory, ownership, size limits, and ordered part data. Complete using the supported checksum protocol.
7. Read the completed object metadata, capture the exact version/checksum, and mark the asset UPLOADED.
8. A lost completion response is reconciled by unique object key and version; do not start a second upload blindly.
9. Abandoned uploads are aborted by explicit maintenance and a lifecycle backstop.

Use approximately 64 MiB parts and four concurrent uploads as tunable browser defaults, with a smaller final part. Stay within current S3 part limits. The canonical checksum is not inferred from a multipart ETag. A completed multipart ETag is not necessarily an MD5 digest. [S3 multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html).

Define two separate integrity values. The browser computes a whole-file SHA-256 incrementally in bounded memory and supplies it at completion; the worker verifies that value while streaming the exact source download. Separately use S3's supported multipart SHA-256 part/composite checksum protocol for upload transport integrity. Persist algorithm and checksum type with the S3 value; a composite multipart checksum is not the whole-file SHA-256 and must never be compared as though it were. Resume validates the part ledger and recomputes the whole-file digest from the reselected local source when required. Do not buffer a 20 GiB file in browser or Lambda memory. Freeze this protocol in the upload schema and cover it with a multipart fixture before implementing the UI.

Suggested default upload limit is 20 GiB, expanded scene limit 40 GiB, and 20,000 files. These are application limits chosen for first-release testability, not S3 limits. The selected utility task must have enough scratch storage for the compressed source, extracted source, temporary work, and overhead. Raising limits requires a matching storage profile and acceptance fixture.

### 9.3 Asset states and deletion

| State | Meaning |
|---|---|
| UPLOADING | Multipart session exists and source is not usable |
| UPLOADED | Immutable object is complete; Blender validity is not yet established |
| VALIDATED | At least one compatible preflight result exists for this source and adapter version |
| INVALID | A recorded preflight failed; source remains downloadable |
| DELETING | New references are blocked; cleanup is in progress |
| DELETED | User access is removed and deletion reconciliation has completed |

Preflight cache keys include asset object version, Blender image digest, inspector version, and relevant inspection options. A result from an old adapter must not validate a new one automatically.

Assets referenced by active or retained jobs cannot be deleted without resolving those references. Prefer archive/hide in the normal UI. A destructive project deletion first cancels active jobs and then performs resumable cleanup after executions settle. Retention and cleanup rules are defined in section 23.

## 10 Job configuration and profiles

### 10.1 Immutable render job request

A render request references assetId, projectId, profileId and profileVersion, Blender version, frame selection, optional scene name, supported render overrides, task grouping, concurrency, retry policy, queue wait policy, runtime limits, and output retention.

The API validates syntax and entitlement, freezes the requested profile version, creates the job intent, and schedules preflight. At acceptance, requestedConfig and requestDigest are immutable; effectiveConfig and configDigest remain unset until preflight resolves inherited values. The planner then freezes one canonical effectiveConfig object and SHA-256 configDigest. Every render task references that digest. Any change in source, effective settings, Blender image, or device policy creates a new job.

Separate reproducibility from placement. configDigest covers exact source identity, resolved scene/frame selection, output-affecting render settings, Blender/driver image compatibility, architecture, and allowed device behavior. It excludes purchase model, queue ARN, concurrency, retention, and attempt number. The immutable executionPolicy records those operational choices and any allowed fallback. A compatible Spot-to-On-Demand move can therefore preserve configDigest; an image or device-policy change cannot. Canonicalization and digest fields are shared contracts, with fixtures proving stable serialization.

Profile edits create new versions. A running or queued job continues using its frozen profile and pinned Batch job-definition revision/image digest. Preserve required old revisions until all referencing jobs finish.

### 10.2 Provisioned capabilities and runtime profiles

Infrastructure configuration owns network mode, enabled platforms, queues, compute environments, approved instance types, GPU AMI policy, maximum vCPUs per environment, IAM roles, image catalog, and storage settings.

Runtime profiles own choices within those capabilities: CPU/RAM/GPU requests, frame grouping, logical concurrency, retry counts, startup/wait limits, and explicit selection of a provisioned fallback profile. Runtime configuration cannot silently expand the installed resource envelope.

| Default profile | Platform and purchase model | Starting task resources | Use |
|---|---|---|---|
| Economy GPU | Batch EC2 NVIDIA Spot | 4 vCPU, 12 GiB RAM, 1 GPU | Main low-cost render profile |
| Reliable GPU | Batch EC2 NVIDIA On-Demand | 4 vCPU, 12 GiB RAM, 1 GPU | Explicit alternative or opted-in fallback |
| CPU | Batch Fargate On-Demand | 4 vCPU, 8 GiB RAM | CPU rendering and small scenes |
| Utility | Batch Fargate On-Demand | 2 vCPU, 8 GiB RAM | Preflight and bounded output packaging |

These starting resources must be validated against actual supported instance/task sizes. GPU instance candidates initially include g5.xlarge and g6.xlarge where supported and tested, with GPU-compatible ECS AMIs and adequate disk. Do not admit a type based only on the existence of a GPU: architecture, vendor, driver, VRAM, Blender adapter, and available host RAM must all fit. Leave room for the ECS agent and operating system.

Utility images include the exact Blender binary needed for inspection. The worker catalog can distribute separate CPU and GPU images to avoid downloading CUDA libraries for utility tasks. Fargate does not support GPU jobs. [Fargate restrictions](https://docs.aws.amazon.com/batch/latest/userguide/fargate-job-definitions.html).

### 10.3 Initial limits

| Setting | Default | Meaning |
|---|---|---|
| Active logical jobs | 5 | Includes validation and paused recoverable jobs |
| Installation admitted tasks | 8 | Includes submitted, starting, running, and unresolved attempts |
| Per-job admitted render tasks | 4 | User may lower; increase within installation ceiling |
| GPU Spot environment maximum | 16 vCPU | Installed capacity parameter, not a dollar ceiling |
| GPU On-Demand environment maximum | 16 vCPU | Separate envelope; fallback never implicit |
| Fargate environment maximum | 16 vCPU | Shared CPU/utility capacity |
| Frames per task | 5 | Fixed deterministic chunks initially |
| Maximum frames per render job | 10,000 | Explicit first-release application limit |
| Render attempt runtime | 60 minutes | Configurable; long-frame scenes may need more |
| Utility attempt runtime | 15 minutes | Configurable memory/scratch limits also apply |
| Whole render-job deadline | 72 hours after acceptance | Includes preflight, planning, waiting, held time, retries, and rendering |
| Automatic logical attempts per render task | 3 total | Includes initial execution, not three extra retries |
| Queue wait warning | 10 minutes | Explain capacity wait without immediate failure |
| Maximum queue wait | 60 minutes | Hold/cancel according to explicit policy |
| Startup warning | 10 minutes | Image pulls and host startup are visible |
| Maximum startup interval | 30 minutes | Reconcile and terminate stuck starts conservatively |
| Heartbeat interval | 60 seconds | Wrapper liveness while active |
| Stale heartbeat warning | 5 minutes | Trigger diagnosis; never steal solely on elapsed time |
| Frame manifest settlement window | 5 minutes | Reconcile S3 before retrying missing outputs |
| Reconciliation cadence | 5 minutes | Bounded queries of active installation work |
| Event/command queue retention | 4 days | Dead-letter retention 14 days |
| Normal application log retention | 14 days | Owner may extend |
| Successful output retention | 30 days | Visible on job confirmation |
| Archive retention | 7 days | Regenerable selected-result bundle |
| Abandoned multipart lifetime | 1 day | Explicit abort plus lifecycle backstop |

Application limits are configurable but must be validated against service limits and release-tested envelopes. Batch can exceed maxvCpus by one instance in documented situations, so do not present it as an absolute instance count or dollar cap. [Batch compute resources](https://docs.aws.amazon.com/batch/latest/APIReference/API_ComputeResource.html).

Freeze the whole-job deadline at acceptance and display it on the job. On expiry, enter CANCEL_REQUESTED with reason JOB_DEADLINE, block new work, and settle through the normal cancellation path. This is an admission and stop policy, not a guarantee that AWS termination is instantaneous. Resume does not extend it; the owner creates a new job with an explicitly longer policy when necessary. Utility-only archive runs use a separate one-hour acceptance-to-settlement deadline, including queue time.

### 10.4 Cost and fallback policy

Spot is the default GPU purchase model. Fallback is OFF by default. If enabled, the job freezes a specific compatible On-Demand profile and a wait threshold. Migration to that queue requires cancel/terminate of the superseded Batch execution and confirmation that it is terminal before creating a new logical attempt.

A fallback must preserve source, Blender version, output settings, architecture, and device compatibility. Changing CPU/GPU rendering or precision-sensitive behavior is a new job rather than transparent fallback. Display any purchase-model change in history.

Estimates use instance/profile prices with source and timestamp plus measured matching task durations. Separately account for startup, image downloads, scene transfer, retries, spare capacity, storage, logs, IPs, utility tasks, and user downloads. Actual per-job instance cost is an allocation estimate if jobs share a host. Do not label task-vCPU-seconds as the AWS bill.

A soft monetary threshold may stop new admissions based on an estimated committed cost, but must be labelled approximate. AWS billing and budget notifications are delayed. The mandatory controls are bounded admission, runtime, retry count, storage retention, and an emergency stop.


## 11 Persistent records and access patterns

### 11.1 General rules

Use generated ULIDs or equivalently sortable opaque identifiers. Timestamps use UTC ISO 8601 with consistent millisecond precision in JSON and integer epoch seconds only for DynamoDB TTL. Store bytes as integers and resource memory as MiB. Record schemaVersion and revision on mutable records.

Use three DynamoDB on-demand tables: App, Work, and WorkerCoordination. This separates user/application metadata, authoritative task/output state, and limited worker coordination permissions. It is a deliberate small table boundary, not a requirement to put every domain concept in a single table.

Do not put scenes, long logs, complete frame arrays for large jobs, or large manifests in DynamoDB items or queue messages. Store large documents in S3 and reference bucket/key/version/checksum. Keep item sizes comfortably below DynamoDB limits.

Every index is an eventually consistent discovery mechanism. Before authorizing access or changing state, read or conditionally update the authoritative base record. Use strong reads when a decision depends on the latest state. An index result never grants permission or proves a slot is free.

### 11.2 App table

Use PK and SK string keys. All keys begin with the installation prefix where applicable.

| Record | PK | SK | Main fields |
|---|---|---|---|
| Installation | I#installationId | META | ownerSub, releaseVersion, admissionOpen, maxAdmittedTasks, admittedCount, revision |
| Project | I#installationId#PROJECT#projectId | META | ownerSub, name, state, createdAt |
| Asset | I#installationId#ASSET#assetId | META | projectId, ownerSub, state, S3 pointer, checksums, referencedByCount |
| Asset reference | Asset PK | REF#runId | runKind, createdAt |
| Upload | I#installationId#UPLOAD#uploadId | META | assetId, multipartUploadId, declaredBytes, expiry, completion state |
| Render job | I#installationId#JOB#jobId | META | projectId, assetId, ownerSub, status, requested/effective config pointers, counts, admittedCount, revision |
| Job retention pin | Render job PK | PIN#dependentRunId | dependent kind and retention reason |
| Profile version | I#installationId#PROFILE#profileId | V#zeroPaddedVersion | validated config, createdAt, compatibility key |
| Profile pointer | Profile PK | CURRENT | currentVersion, enabled |
| Archive request | I#installationId#ARCHIVE#archiveId | META | sourceJobId, selected-frame manifest, state, artifact pointer, expiry |
| Idempotency | I#installationId#IDEMP#ownerSub#operation | KEY#clientKeyHash | requestHash, resourceId, response code, expiresAt |
| Audit entry | I#installationId#AUDIT | timestamp#eventId | actor, action, target, redacted details |

Two GSIs are enough for the first implementation:

- ListIndex: listPK identifies one collection, such as owner projects, project assets, project jobs, installation profiles, or installation archives. listSK is createdAt#resourceId. Each resource has one canonical list collection. Dashboard active work uses ActiveIndex instead of adding overlapping indexes.
- ActiveIndex: activePK identifies I#installationId#ACTIVE#runKind for live render/archive runs, or I#installationId#EXPIRY#recordKind for due maintenance records. activeSK is nextCheckAt#resourceId for active work or expiresAt#resourceId for expiring records. A record belongs to one of these categories at a time; completed runs transition from active discovery to expiry discovery.

If upload records require both display and expiry, ListIndex carries display and ActiveIndex carries expiry. Audit uses its base partition. Cross-project historical search is deferred; the dashboard shows active runs and a bounded recent collection maintained only if a real UI requirement justifies it.

A job record stores counters for expectedFrames, committedFrames, plannedRenderTasks, failedRenderTasks, settledRenderTasks, admittedCount, planningCursor, cancellationGeneration, and retentionPins, plus immutable acceptedAt and deadlineAt. Small requested/effective configurations can be inline; larger preflight inventories live in S3.

### 11.3 Work table

Partition key is I#installationId#RUN#runId. Render runs use jobId; archives use archiveId. Store runKind and authoritative App record key on the run header. Inspector tasks live within the render run.

| SK pattern | Record | Main fields |
|---|---|---|
| META | Run header | runKind, App reference, schemaVersion |
| TASK#taskId | Logical task | kind, frame range/list pointer, status, currentAttempt, configDigest, committedCount, admission token |
| ATTEMPT#taskId#number | Logical attempt | queue, definition revision, status, submit request hash, Batch IDs, winner ID, timestamps, failure |
| FRAME#zeroPaddedFrame | Canonical frame | source task/attempt, configDigest, exact artifact pointers, committedAt, provenance |
| PLAN#pageNumber | Planning marker if needed | deterministic page digest and completion |
| EVENT#eventId | Bounded event audit | source, applied result, timestamp, expiry |

Do not store an unbounded list of physical Batch IDs in one attempt record. Keep a small winner pointer and create EXECUTION#taskId#attempt#batchJobId rows for observed physical executions. Each records provider status and whether it is the winner, duplicate, or unknown.

A sparse ReadyIndex on logical tasks uses readyPK = I#installationId#RUN#runId#READY and readySK = notBefore#taskId. Query ready tasks for selected active runs. Remove ready-index fields when a task is admitted. A strong conditional update resolves stale index results.

Base-key queries list tasks, attempts, and frames by SK prefix. No production scheduling, progress, or cleanup path may require an unbounded DynamoDB Scan.

### 11.4 WorkerCoordination table

Use the same run PK and SK = TASK#taskId#ATTEMPT#number. The control application creates each record before any Batch submission.

Fields: schemaVersion, taskKind, requestDigest, configDigest when resolved, admissionToken, eligible, revoked, winnerBatchJobId, winnerExecutionId, claimedAt, heartbeatAt, currentPhase, currentFrame, and expiresAt for eventual cleanup after terminal retention.

Workers may read and conditionally update coordination records. They may not write App or Work. The role cannot create infrastructure, submit Batch jobs, edit profiles, delete data, or access unrelated buckets. Restrict coordination IAM actions and installation key prefix; where practical restrict writable attributes without breaking conditional expressions.

Worker coordination is not authoritative proof of artifact completion. The application verifies provider identity and output manifests before canonical commits. The trust model remains one owner with trusted workloads; table-level restrictions do not make arbitrary malicious scenes safe.

### 11.5 Transaction boundaries

Use DynamoDB transactions for multi-record invariants inside this account/region:

- Job creation: idempotency record, job record, asset reference, asset reference count.
- Admission: eligible task/attempt, job admitted count/state, installation admitted count/gate, coordination record.
- Frame acceptance: absent canonical frame, expected current task attempt, matching coordination winner, job generation/state, counters.
- Slot release: unreleased admission token, task/attempt state, job count, installation count.
- Deletion admission: no active executions or retention pins, asset reference changes, deletion state.

DynamoDB transactions support bounded item counts and bytes; do not attempt to create all frame tasks or remove an entire project in one transaction. A transaction cannot perform two operations against the same item; combine conditions and mutations for that item into one operation. [DynamoDB transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html).

TTL is for eventual garbage collection, never locks, cancellation, permission expiry, or precise retention enforcement. Application code checks expiry timestamps explicitly. [DynamoDB TTL](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html).

## 12 State machines and invariants

### 12.1 Render job states

| State | Meaning and exit condition |
|---|---|
| ACCEPTED | Durable intent exists; preflight dispatch pending |
| VALIDATING | Preflight is admitted or executing |
| PLANNING | Effective configuration is frozen; task records are being materialized |
| QUEUED | Render tasks exist; none has yet begun useful work |
| RUNNING | At least one task has started and the run is incomplete |
| HELD | No new work admitted until a documented recoverable issue is resolved |
| FINALIZING | Required frames are present; provider executions and output manifest are settling |
| SUCCEEDED | Every required frame is committed, output manifest exists, and executions are terminal |
| FAILED | Work has settled with a permanent error or missing frames after retry policy is exhausted |
| CANCEL_REQUESTED | New work is blocked and live/ambiguous executions are being stopped |
| CANCELLED | Cancellation has settled; completed frames remain available |

Terminal states are SUCCEEDED, FAILED, and CANCELLED. HELD is recoverable and remains discoverable as active work. If a job is held while some admitted work is still running, show those executions separately and retain their admission slots.

Permitted normal path is ACCEPTED to VALIDATING to PLANNING to QUEUED/RUNNING to FINALIZING to SUCCEEDED. A validation error can transition to FAILED after its execution settles. Recoverable dispatch/capacity issues may lead to HELD. Cancellation can be requested from any nonterminal state. Terminal states do not regress due to delayed events.

Archive requests use ACCEPTED, QUEUED, RUNNING, SUCCEEDED, FAILED, CANCEL_REQUESTED, and CANCELLED with equivalent execution accounting.

### 12.2 Logical task states

READY, SUBMITTING, SUBMISSION_UNKNOWN, SUBMITTED, STARTING, RUNNING, SETTLING, RETRY_WAIT, BLOCKED, SUCCEEDED, FAILED, CANCEL_REQUESTED, and CANCELLED.

A logical task has one current logical attempt and may have multiple observed physical Batch executions if a submission response was lost. Batch-native retries are set to one. A new application retry creates a new attempt number.

A task with all frames committed can enter SETTLING while its worker exits. Do not release its admission slot until every known physical execution for the admitted attempt has become terminal and unresolved submissions have been reconciled.

### 12.3 Required invariants

| ID | Invariant |
|---|---|
| I01 | Input, requested configuration, profile version, and approved execution definitions/images are frozen at acceptance. Preflight resolves effective configuration once; that configuration and its digest are immutable thereafter. |
| I02 | A frame is complete only when its expected artifact set is validated and committed canonically. |
| I03 | Duplicate events cannot increment progress twice. |
| I04 | A late event cannot regress a terminal job or overwrite an accepted frame. |
| I05 | Cancellation blocks new admissions immediately through an authoritative conditional check. |
| I06 | Each admission token is released at most once and remains counted while execution is unresolved. |
| I07 | At most one physical execution is allowed to perform useful work for a logical attempt. |
| I08 | Retry count, purchase-model fallback, and runtime policies are explicit and bounded. |
| I09 | Every nonterminal run is discoverable for reconciliation without a full-table scan. |
| I10 | No source or output version referenced by active/retained work is removed by cleanup. |
| I11 | Failure of a queue send after durable intent creation cannot strand the job permanently. |
| I12 | A user-visible success is stronger than a provider process exit code of zero. |

I07 is implemented by conditional worker claims. It does not promise exactly one Batch launch or exactly one billable container startup. Duplicate physical launches can temporarily consume resources, but losing executions must exit before downloading the scene or rendering.

### 12.4 Cancellation race policy

The cancellation API transaction increments cancellationGeneration and sets CANCEL_REQUESTED. Admission and canonical frame commits condition on the current generation and allowed job state. Frames committed before that transaction remain valid. A manifest processed after cancellation is not added to the cancelled job's canonical frame set, even if its file was uploaded earlier.

The cancellation handler revokes coordination records and issues provider cancellation/termination for every known nonterminal execution. Recheck provider status after races between queued and running states. Do not mark CANCELLED merely because a CancelJob or TerminateJob request returned successfully.

Ambiguous submissions remain discoverable by deterministic names and tags. Repeated cancellation passes stop any late-discovered physical jobs. Known worker heartbeats may help diagnosis, but provider reconciliation determines when cancellation has settled.

## 13 Durable command and event processing

### 13.1 Queue contracts

Use separate SQS Standard queues for commands and events, each with a dead-letter queue. Messages contain small references, never scene content, long logs, credentials, or presigned upload URLs.

~~~json
{
  "schemaVersion": 1,
  "messageId": "01EXAMPLE",
  "installationId": "install_example",
  "type": "DISPATCH_RUN",
  "runKind": "RENDER",
  "runId": "01JOB",
  "generation": 0,
  "createdAt": "2026-09-13T12:00:00.000Z"
}
~~~

Command types initially include START_PREFLIGHT, PLAN_RUN, DISPATCH_RUN, RECONCILE_RUN, CANCEL_RUN, RESUME_RUN, PREPARE_ARCHIVE, and DELETE_RESOURCE. Consumers reload authoritative state; message contents alone do not authorize an action or select arbitrary AWS resource ARNs.

Use bounded Lambda runtimes, bounded message batches, visibility timeout comfortably exceeding processing time, partial batch failure responses, exponential backoff, and dead-letter routing. Example starting configuration: 60-second handler timeout, 360-second visibility timeout, batch size five, and five receives before dead-lettering. Tune only after measured evidence.

### 13.2 Durable intent before messaging

The API transaction persists requested work before trying to send its command. If SQS succeeds, update dispatch metadata opportunistically. If it fails, return the durable accepted resource and leave nextCheckAt due. The reconciler republishes pending work.

A client retry with the same idempotency key returns the same resource. A repeated command executes state-dependent no-op behavior where work is already planned, admitted, cancelled, or terminal. A queue message is a wake-up signal; DynamoDB is the durable statement of intent.

No request may return an invented success after a failed durable write. If the database transaction fails, return an error with a retryable classification and preserve client idempotency behavior.

### 13.3 Reducer behavior

Normalize S3 and Batch envelopes, validate installation and queue/bucket scope, load correlated records, apply conditional transitions, and record a bounded audit result. Events may be duplicated or reordered. A stale phase event is ignored; a terminal provider observation triggers settlement rather than direct user-visible success.

S3 events may arrive more than once and out of order. Deduplication by message ID alone is insufficient because two notifications may represent the same semantic frame. The canonical frame key and transaction provide semantic deduplication. [S3 event behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-how-to-event-types-and-destinations.html).

Unexpected versions or malformed messages go to a diagnostic/dead-letter path with a stable code. Transient AWS throttles are retried. Permanent schema errors must not loop indefinitely.

### 13.4 Reconciliation

Every five minutes, query active render/archive records due for checking, plus due upload/deletion records as needed. Page results and cap work per invocation. Persist nextCheckAt with jitter to avoid synchronized retries. Use continuation commands when the current invocation budget is exhausted.

For each run:

1. Repair pending initial dispatch and incomplete planning pages.
2. Inspect SUBMITTING/SUBMISSION_UNKNOWN attempts for physical Batch jobs.
3. Describe known nonterminal executions in supported batch sizes.
4. Compare provider state, coordination winner, heartbeat, canonical frames, and expected manifests.
5. Reconcile missing S3 notifications by listing only known attempt/execution manifest prefixes.
6. Apply settlement, retry, timeout, hold, or cancellation decisions.
7. Release slots using idempotent admission tokens only when safe.
8. Dispatch more ready work when capacity and job policy allow.
9. Repair counters from authoritative base-key records if a consistency check detects disagreement.
10. Persist actionable status and the next required check.

At idle the reconciler performs a small bounded query and exits. That has metered service cost. Do not add a continuously running scheduler to avoid these inexpensive calls.

## 14 Planning and admission

### 14.1 Preflight and deterministic task planning

Preflight runs only after explicit job submission. It writes a versioned result manifest containing source checksum, selected scene, dimensions, frame defaults, renderer settings, dependency findings, and supported/unsupported features. It does not fan out tasks.

The planner validates that result, freezes effectiveConfig and configDigest, computes the ordered inclusive frame sequence, and chunks it deterministically. For start 1, end 12, step 2, and chunk size 3, the tasks are [1, 3, 5] and [7, 9, 11]. Persist zero-padded task IDs based on deterministic chunk index.

Plan at most a bounded page, for example 25 tasks, per transaction. In the same transaction, conditionally advance the job planning cursor. A retried page must produce the identical keys and digest. Do not change chunk boundaries after dispatch starts. Adaptive chunk sizing may choose a fixed size before planning in a later version.

### 14.2 Application admission

Admission controls logical tasks submitted to Batch. It does not replace Batch's resource scheduler.

For a selected ready task, transact:

- Job is eligible, generation unchanged, and per-job admitted count is below its frozen limit.
- Installation admission is open and admitted count is below its configured limit.
- Task is READY or eligible RETRY_WAIT and has no outstanding admission.
- Create the next attempt and coordination record, set task SUBMITTING, assign a unique admissionToken.
- Increment job and installation admitted counts.

Then call Batch outside the transaction. Do not decrement counts just because the provider call timed out.

Select active jobs in a deterministic rotating order, weighted by a small explicit priority if supported. Admit at most a small burst per run before considering another. Within a run, use notBefore/task order. This prevents a long animation from filling the entire queue indefinitely. No cross-user fair-share scheduler is required in single-owner v1.

Lowering a limit blocks new admissions until existing work falls below it; it does not silently kill running work. Emergency stop is a separate explicit action.

### 14.3 Capacity and scheduling limitations

Use individual Batch jobs for chunks in v1. Array jobs are deferred because per-task retries, partial frame recovery, cancellation, and physical execution accounting are simpler with individual submissions.

Do not mix EC2 and Fargate compute environments in one queue. Use provider-compatible definitions and overrides. Use CPU/GPU resource requirements consistently with the selected Batch definition format. Choose one Batch definition representation in code and test its SDK request shape; do not mix containerProperties and ecsProperties override conventions accidentally.

Keep a bounded number of submitted tasks rather than submitting all 10,000 frames at once. Queued and starting tasks count toward admission. Waiting-for-capacity tasks consume logical admission until cancelled or settled, which must be visible to the user.

## 15 Batch submission and ambiguous outcomes

AWS Batch SubmitJob does not expose a client idempotency token in its documented request. A deterministic job name is a correlation value, not an exactly-once guarantee. The following algorithm is a Blendfarm design requirement. [SubmitJob API](https://docs.aws.amazon.com/batch/latest/APIReference/API_SubmitJob.html).

### 15.1 Submission sequence

1. Persist attempt intent and admission token. Write the immutable S3 task request, then persist its exact version/checksum, frozen provider request digest, and coordination eligibility before making an external submission. A crash before the request pointer is durable must be recoverable without submitting an incomplete request.
2. Use a deterministic job name such as bf-installShort-runId-taskId-a0001, within AWS naming limits.
3. Tag the execution with installationId, runId, runKind, taskKind, taskId, attempt number, and requestDigest or a bounded digest prefix; include configDigest when resolved. Pass a full manifest pointer through the trusted container command.
4. Submit a pinned job-definition revision and explicit resource overrides, timeout, and retryStrategy attempts=1.
5. Persist the returned Batch job ID and mark SUBMITTED.
6. If the call succeeds but persistence fails, leave the durable intent for reconciliation.
7. If the response is ambiguous, mark SUBMISSION_UNKNOWN and retain the admission token.

Disable automatic SDK retries for the non-idempotent SubmitJob call where they could duplicate launches; implement classified retry behavior in this adapter. Ordinary read and idempotent update APIs may use bounded SDK retries.

A definitive client-side validation or authorization error may release the slot and fail/hold the task after confirming no accepted execution exists. Timeouts, connection resets after transmission, and ambiguous server errors are not definitive rejection.

### 15.2 Recovering an unknown submission

Use Batch ListJobs with the exact deterministic JOB_NAME filter on the known queue, paginate, and DescribeJobs to verify candidate tags and the request's pinned resources. Observe that ListJobs filtering changes status-filter behavior; do not assume a default status query finds all matching executions. [ListJobs API](https://docs.aws.amazon.com/batch/latest/APIReference/API_ListJobs.html).

Allow a bounded settlement interval for delayed visibility. If multiple candidates appear, record all of them. The coordination winner determines which may render; terminate nonwinning candidates when safe.

If no candidate becomes discoverable, a bounded resubmission may reuse the same logical attempt, name, and coordination record. This can produce duplicate physical startups. It cannot authorize two useful workers because the claim is shared. Cap such ambiguous resubmissions, record each transport attempt, and hold for operator attention when ambiguity remains. Do not retry forever.

### 15.3 Worker claim

Before downloading a scene, the wrapper uses AWS_BATCH_JOB_ID and a generated execution ID to conditionally set winnerBatchJobId in the precreated coordination record only if eligible, not revoked, and no winner exists. A reconnect by the same physical Batch job can read the existing claim; another physical job loses and exits as DUPLICATE_EXECUTION without rendering.

The event handler verifies that the winner's provider job belongs to the expected queue, definition revision, and correlation fields before accepting artifacts. A worker-provided job ID is not independently trusted proof.

Do not steal a claim solely because heartbeatAt is stale. First terminate or otherwise verify the previous physical execution is terminal, settle its artifacts, and create a new logical attempt with a new coordination key. This avoids overlapping Blender processes after a network partition.

## 16 Worker specification

### 16.1 Image and host contract

Publish separate CPU and GPU image variants for each supported Blender version. Each image contains the wrapper, trusted Blender driver scripts, pinned Python dependencies, checksum utilities, and supported image inspection/preview utilities. Render-time package installation and downloading Blender binaries are prohibited.

GPU hosts use a tested GPU-compatible ECS AMI and compatible NVIDIA drivers. Containers include compatible userspace libraries. GPU visibility and actual device selection are validated during worker startup. The release catalog records exact image digest, architecture, GPU backends, minimum driver requirements, supported instance families, and test evidence.

Run the container as a nonroot user, without privileged mode or host filesystem mounts. Use task-local scratch storage and explicit disk reservations. Do not use a shared writable EFS directory or assume cached scene files exist.

Start with 100 GiB of Fargate ephemeral storage for CPU and utility definitions and an encrypted 120 GiB gp3 root volume with delete-on-termination for GPU hosts. Limit each task's working files to 80 GiB and measure image/OS overhead before certifying these values. Fargate images consume part of task ephemeral storage, so the configured total is not all available for scenes. Additional Fargate storage and EC2 volumes are active-work costs that must appear in estimates. [Fargate storage](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-storage.html), [Fargate pricing](https://aws.amazon.com/fargate/pricing/).

The initial GPU instance allowlist has one GPU per host and each render requests that GPU, permitting only one render task per host. Supporting larger hosts or multiple render tasks per host requires a tested disk-packing calculation, including all concurrent scratch budgets and image layers; Batch CPU/RAM/GPU scheduling must not be mistaken for enforcement of per-task scratch reservations. Bound extracted bytes and pending outputs continuously, delete uploaded temporary frame files when safe, and fail with RESOURCE_EXHAUSTED before consuming the host's safety reserve. Test crash-leftover cleanup on a reused host as well as delete-on-termination.

### 16.2 Task request manifest

Store the immutable request in S3 before submitting Batch. The command receives only its bucket, key, exact version, checksum, and identifiers.

~~~json
{
  "schemaVersion": 1,
  "installationId": "install_example",
  "runKind": "RENDER",
  "taskKind": "RENDER",
  "runId": "01JOB",
  "taskId": "000002",
  "attempt": 1,
  "configDigest": "sha256:example",
  "source": {
    "bucket": "installation-data-bucket",
    "key": "inputs/asset_example/source.zip",
    "versionId": "exampleVersion",
    "sha256": "example"
  },
  "sceneEntry": "scene/main.blend",
  "frames": [6, 7, 8, 9, 10],
  "blenderVersion": "release-catalog-version",
  "devicePolicy": "OPTIX_WITH_CUDA_FALLBACK",
  "render": {
    "engine": "CYCLES",
    "resolutionX": 1920,
    "resolutionY": 1080,
    "resolutionPercentage": 100,
    "samples": 128,
    "format": "PNG"
  },
  "limits": {
    "runtimeSeconds": 3600,
    "scratchBytes": 85899345920,
    "maxExpandedSourceBytes": 42949672960
  }
}
~~~

The actual release catalog supplies version and digest values; these example placeholders are not deployable defaults. Manifest sizes are bounded. Large expected-output inventories use referenced documents.

### 16.3 Execution sequence

1. Load and verify the request manifest and wrapper/schema compatibility.
2. Claim the attempt before expensive work.
3. Report starting/heartbeat and validate local disk, memory, Blender binary, and requested device.
4. Download the exact source object version and verify its checksum.
5. Extract and validate paths into a unique scratch directory.
6. Open the selected scene with automatic script execution disabled.
7. Apply the frozen effective settings after opening the scene; do not let file settings overwrite explicit overrides.
8. Validate supported output shape and select CPU or an allowed GPU backend.
9. Start one Blender process for the task and render frames in order.
10. After each frame, validate the expected output, calculate checksum, upload artifacts, and publish its manifest.
11. Bound any overlap between rendering and uploads so completed frames do not exhaust disk.
12. Publish a task summary manifest, flush logs, and exit.
13. Remove local scratch on normal exit; termination of the instance/task handles crash leftovers.

Use subprocess argument arrays and trusted scripts, never a shell command assembled from filenames or render options. The intended Blender invocation uses background mode, disabled auto-execution, and an explicit nonzero Python failure exit code. Verify exact flags and driver behavior using the pinned binary's help output and real fixtures; current upstream documentation availability is not treated as test evidence.

### 16.4 Render driver and GPU behavior

The trusted driver controls frame selection and output filenames through Blender's Python API. It emits structured progress on a separate recognizable channel; arbitrary Blender stdout is log data, not authoritative frame completion.

Use one Blender process per chunk so scene loading can be amortized. Upload completed frames promptly. If a process crashes on frame 9 after frames 6 through 8 were saved, retry only the missing frames under a new attempt.

CPU mode never invokes GPU-only setup. GPU mode selects an explicitly compatible device and records the actual backend/device. Failure to find the requested GPU must fail clearly; silently running on CPU can create a large unexpected bill and change performance assumptions.

The current legacy engine/version strings and command-line output naming are references only. Create compatibility fixtures for every shipped version. Reject unsupported compositor file-output nodes, external output paths, or video formats until their artifact contracts are implemented.

### 16.5 Signals and liveness

The wrapper starts Blender in a process group, forwards termination, stops starting new frames, and attempts bounded upload of already completed files. A forced shutdown can interrupt the current frame. Do not promise checkpointing within a frame or depend on receiving a Spot warning.

Heartbeat the coordination record every 60 seconds with phase, current frame, and timestamp while the wrapper is alive. A separate heartbeat thread/process must remain responsive during a long Blender render. If heartbeat writes fail, log and retry briefly; before starting another frame revalidate the claim. On revoked claim or loss of ownership, stop useful work.

Set both a wrapper wall-clock deadline and a Batch attempt timeout. Batch timeout begins from its attempt startedAt and does not replace application queue/startup deadlines. AWS sends termination signals with a limited grace period. [Batch timeouts](https://docs.aws.amazon.com/batch/latest/userguide/job_timeouts.html).

### 16.6 Worker outcomes

| Code family | Meaning | Default application action |
|---|---|---|
| SUCCESS | Expected artifacts published | Settle and verify; never trust code alone |
| DUPLICATE_EXECUTION | Another physical execution owns the attempt | No render retry; account for duplicate termination |
| CANCELLED | Revoked or terminated intentionally | Preserve prior canonical frames |
| INVALID_SCENE | Unsupported/corrupt scene or missing dependency | Permanent error |
| INCOMPATIBLE_RUNTIME | Wrong version, GPU backend, architecture, or driver | Hold/fail with profile or installation diagnosis |
| RESOURCE_EXHAUSTED | RAM, VRAM, or scratch exhausted | No automatic resource expansion |
| TRANSIENT_IO | Retryable S3 or temporary network failure | Bounded retry under task policy |
| RENDER_FAILED | Blender failure without transient classification | Limited retry only if policy explicitly classifies it |
| INTERNAL_WORKER_ERROR | Wrapper or protocol defect | Preserve diagnostics; fail/hold rather than repeat indefinitely |

Use stable numeric exit codes chosen in the implementation contract and a structured error manifest where possible. Preserve raw provider reason alongside normalized classification.

### 16.7 Preflight and archive task contracts

Use three taskKind values: INSPECT, RENDER, and ARCHIVE. runKind identifies the owning render or archive run; an INSPECT task belongs to a RENDER run. Every task follows the same durable submission, worker claim, heartbeat, cancellation, timeout, and physical-execution settlement rules. Utility tasks do not create FRAME records or increment render-frame counters.

An INSPECT request freezes the exact source version/checksum, requestedConfig, requestDigest, inspector image digest, scene selection, and extraction/runtime limits. It has no final render configDigest yet. Its inspection.json manifest contains schemaVersion, run/task/attempt/provider identifiers, requestDigest, source identity, inspector/driver versions, selected scene, supported scene inventory, resolved render settings, frame selection, dependency findings, warnings, and a normalized outcome. Large inventories use bounded referenced objects. Inspection reads the scene with auto-execution disabled; it does not render the animation. Compatibility with the eventual renderer is certified by the release catalog.

The reducer validates the winning inspection manifest and exact source/request identity, then waits for the physical execution to settle. A single conditional transition accepts the inspection, freezes effectiveConfig/configDigest, and advances to PLANNING. Duplicate or competing inspections cannot overwrite that decision. Unsupported scenes fail without render fan-out. Use at most two total utility attempts for classified transient inspection/archive failures by default; deterministic validation failures receive no automatic retry.

An ARCHIVE request freezes a selected-frame source manifest with exact object versions, selectionDigest, source-job pin, safe archive entry names, size/file limits, and utility image digest. The worker writes the ZIP under its own physical-attempt prefix and publishes archive.json last, containing the selectionDigest, exact ZIP version, byte count, checksum, entry count, and normalized outcome. The reducer checks identity, claim, source pin, expected selection, and artifact metadata before atomically setting the archive's canonical artifact pointer. It does not trust a worker-written public destination or a zero exit code. Cancellation prevents late canonical acceptance just as it does for render frames.

Publish inspection.json and archive.json beneath the recognized attempt manifests prefix so S3 notifications and reconciliation discover them. Dispatch validation by taskKind and schemaVersion. Give each utility task the same five-minute manifest settlement window; do not wait indefinitely for a missing utility result. Canonical archive state and download eligibility live in App, and task/attempt history lives in Work.

## 17 Artifact publication and frame commits

### 17.1 Storage layout

Use a separate frontend bucket and versioned data bucket. Example data keys:

~~~text
inputs/{assetId}/source.blend
inputs/{assetId}/source.zip
control/{runId}/effective-config.json
control/{runId}/tasks/{taskId}/attempts/{attempt}/request.json
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/frames/{frame}/image.png
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/frames/{frame}/preview.jpg
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/manifests/frame-{frame}.json
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/manifests/task-summary.json
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/manifests/inspection.json
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/manifests/archive.json
attempts/{runId}/{taskId}/{attempt}/{batchJobId}/archive/results.zip
results/{runId}/output-manifest.json
~~~

Never derive canonical download paths from a filename supplied by the browser. Use generated resource keys and safe Content-Disposition filenames.

### 17.2 Frame manifest

~~~json
{
  "schemaVersion": 1,
  "installationId": "install_example",
  "runId": "01JOB",
  "taskId": "000002",
  "attempt": 1,
  "batchJobId": "provider-job-id",
  "configDigest": "sha256:example",
  "frame": 6,
  "artifacts": [
    {
      "role": "primary",
      "bucket": "installation-data-bucket",
      "key": "attempts/01JOB/000002/1/provider-job-id/frames/000006/image.png",
      "versionId": "object-version",
      "bytes": 1048576,
      "sha256": "example",
      "contentType": "image/png",
      "width": 1920,
      "height": 1080
    }
  ],
  "renderSeconds": 12.4,
  "uploadSeconds": 1.8
}
~~~

Upload artifacts first and the frame manifest last. Record exact object version IDs. A task summary points to frame manifests and reports worker outcome; it cannot override missing frame records.

For PNG, generate a bounded preview after successful primary output validation. EXR originals must remain downloadable; an EXR preview is optional until a supported converter is included and tested. Preview failure should not invalidate a correct primary frame.

### 17.3 Canonical acceptance algorithm

1. Verify event bucket/key/version belongs to a known attempt manifest prefix.
2. Load bounded JSON and validate schema, IDs, frame membership, configDigest, and claimed physical winner.
3. Head the exact artifact versions; verify existence, nonzero size, supported content type, expected dimensions/format metadata, and checksum metadata. Worker fixtures perform actual file decoding. Server validation must not download giant outputs into Lambda.
4. Transactionally create FRAME#frame only if absent; update task committedCount and job committedFrames; condition on current logical attempt, authorized winner, matching job generation, and allowed job status.
5. On duplicate frame key, compare provenance and digest. Identical accepted output is a no-op; conflicting output is recorded and not silently substituted.
6. When all required outputs are present, settle the task and eventually the run.
7. Generate the canonical job output manifest from committed frame rows, including exact version pointers and checksums.

The canonical transaction is the output selection boundary. Multiple physical attempts may leave objects, but only selected artifacts are offered as the job's results.

### 17.4 Settlement and retries

Batch SUCCEEDED without all expected outputs means SETTLING, followed by bounded manifest discovery. It becomes OUTPUT_MISSING if the missing outputs cannot be reconciled. Batch FAILED after some outputs were uploaded still allows those valid manifests to be settled before retry planning, provided cancellation has not revoked acceptance.

Keep the current attempt active through its settlement window. Do not advance to a new attempt and then accept stale manifests from the previous one. Before changing attempts, process known manifest prefixes and freeze the remaining-frame list. Late unaccepted objects remain orphan candidates.

No S3 event ordering assumption is required. No successful frame is counted solely because a log line says it was saved.

## 18 Retry recovery and failure policy

### 18.1 One retry owner

Set Batch retryStrategy attempts=1. Application retries create explicit logical attempts with their own output prefix and coordination key. SQS retries retry handlers, not rendering. SDK retries retry suitable transport operations, not blindly repeating SubmitJob. Keep these layers distinct in code and diagnostics.

Automatic retries preserve configDigest and use only missing canonical frames. With three total attempts, at most two automatic render retries occur. Ambiguous transport resubmissions within one logical attempt have a separate small cap because they can create duplicate physical startup cost.

### 18.2 Failure classification

| Failure | Response |
|---|---|
| Spot host interruption | Settle uploaded frames, then retry remaining frames within budget |
| Temporary S3/network error | Retry bounded I/O first, then logical retry if needed |
| Missing input or invalid permissions | Hold/fail; do not repeatedly launch GPU workers |
| Out of CPU RAM, GPU VRAM, or disk | Explain required resource change; no silent upsize |
| Unsupported scene/version/add-on | Permanent preflight or runtime failure |
| Empty output with process exit zero | Settle, then fail/retry as OUTPUT_MISSING according to policy |
| Queue capacity unavailable | Warn, then hold or use explicitly enabled compatible fallback |
| Lost provider response | Reconcile deterministic submission identity; retain admission |
| Stale heartbeat while Batch RUNNING | Diagnose; terminate before new attempt if restart is necessary |
| Late old-attempt manifest | Ignore for canonical selection and retain audit |
| Duplicate Batch job | Losing worker exits; terminate extra execution if still live |
| App outage while rendering | Workers retain outputs; recover through reconciliation |
| Repeated deterministic frame failure | Exhaust bounded policy and mark task permanently failed |

Default behavior continues independent healthy tasks after an isolated permanent frame failure, then marks the overall render FAILED with partial outputs once everything settles. Widespread installation faults should hold the run and stop new admissions. Do not launch the remaining scene merely to rediscover the same missing-role or incompatible-image error.

### 18.3 User retry action

Retry missing frames creates a new render job linked to the source job. If source and effective configuration are identical, it may adopt already committed frame references with explicit provenance and a retention pin on the source job. That avoids rerendering successful work while preserving immutable terminal history.

Adoption uses paginated idempotent planning; the new job is not dispatchable until its adopted frame set and pin are consistent. A settings change creates a new configDigest and disables adoption. Do not mutate a failed terminal job back into RUNNING.

A resume action for HELD work keeps its immutable configuration and applies only after the recorded blocking condition is resolved. It does not reset consumed attempt budgets. If resources/settings need changing, create a new job.

### 18.4 Emergency stop

Stop farm atomically closes installation admission and sets cancellation intent for active runs through paginated commands. Commands use installation gate checks, so jobs racing with the initial transaction cannot admit new work afterward.

Stop farm must also reconcile and terminate orphan/duplicate Batch executions tagged to the installation. Disabling a compute environment alone is not a promise that running jobs stop or that capacity immediately disappears. Keep the UI in stopping state until provider executions settle and show any unresolved resources.

Resume farm reopens admission; cancelled jobs stay cancelled. Resuming is not an implicit retry of historical work.

## 19 API contract

### 19.1 Conventions

Prefix authenticated application routes with /v1. Use JSON UTF-8, opaque IDs, ISO UTC timestamps, explicit schema versions, and a common error envelope. Validate all inputs on the server. Generate an OpenAPI specification and JSON Schemas from the maintained contracts where possible.

Mutation endpoints that create paid or durable work require an Idempotency-Key. Scope it to owner, operation, and installation, store a request hash, and retain it for 30 days. Same key and same request returns the original result. Same key with a different request returns IDEMPOTENCY_CONFLICT. After expiry, new work is allowed and clients must generate a new key for a new user action.

Use optimistic concurrency with revision or If-Match for profile/settings/project edits. Return 409 for stale edits. Use 202 for accepted asynchronous operations, 201 for synchronously created metadata, 400/422 for validation, 401/403 for authentication/authorization, 404 for missing or inaccessible resource references where appropriate, and 429 for application throttling.

~~~json
{
  "error": {
    "code": "PROFILE_INCOMPATIBLE",
    "message": "This profile cannot render the selected scene with the requested device.",
    "retryable": false,
    "requestId": "request_example",
    "details": {
      "field": "profileId",
      "reason": "GPU_BACKEND_UNSUPPORTED"
    }
  }
}
~~~

### 19.2 Route inventory

| Method and route | Purpose |
|---|---|
| GET /health | Minimal public health |
| GET /v1/installation | Owner-visible version, region, limits, and health summary |
| GET /v1/projects | Paginated project list |
| POST /v1/projects | Create project |
| GET /v1/projects/{id} | Project metadata |
| PATCH /v1/projects/{id} | Rename/archive with revision guard |
| POST /v1/projects/{id}/deletion | Start deliberate resumable deletion |
| GET /v1/projects/{id}/assets | Paginated source versions |
| POST /v1/projects/{id}/uploads | Initiate source upload |
| GET /v1/uploads/{id} | Upload state and resumable inventory |
| POST /v1/uploads/{id}/parts | Issue bounded signed part URLs |
| POST /v1/uploads/{id}/completion | Complete upload and freeze source pointer |
| POST /v1/uploads/{id}/abort | Abort upload |
| GET /v1/assets/{id} | Metadata and inspection results |
| POST /v1/assets/{id}/download | Short-lived authorized source URL |
| POST /v1/assets/{id}/deletion | Delete if references permit |
| GET /v1/profiles | Supported friendly profiles |
| POST /v1/profiles | Create validated profile within installed capabilities |
| POST /v1/profiles/{id}/versions | Create immutable profile version |
| PATCH /v1/profiles/{id} | Enable/disable or select current version |
| POST /v1/projects/{id}/jobs | Create render intent and preflight |
| GET /v1/projects/{id}/jobs | Paginated job history |
| GET /v1/jobs/{id} | Status, effective settings, counts, and cost controls |
| GET /v1/jobs/{id}/tasks | Paginated logical tasks |
| GET /v1/jobs/{id}/tasks/{taskId}/attempts | Attempt and provider history |
| GET /v1/jobs/{id}/frames | Paginated canonical frames |
| POST /v1/jobs/{id}/downloads | Bounded batch of signed artifact URLs |
| POST /v1/jobs/{id}/cancellation | Cancel and return durable stopping state |
| POST /v1/jobs/{id}/resume | Resume eligible HELD job |
| POST /v1/jobs/{id}/retry | Create new job for missing frames |
| POST /v1/jobs/{id}/archives | Prepare selected output archive |
| GET /v1/archives/{id} | Archive status and download eligibility |
| POST /v1/archives/{id}/cancel | Idempotent stop request with normal execution settlement |
| POST /v1/archives/{id}/download | Short-lived URL for the exact retained canonical archive version |
| GET /v1/jobs/{id}/logs | Bounded redacted log page or owner console links |
| POST /v1/installation/stop | Close admission and cancel active work |
| POST /v1/installation/resume | Reopen admission |
| PATCH /v1/installation/settings | Change runtime limits/retention with revision guard |
| GET /v1/diagnostics | Detailed owner-only health |
| POST /v1/diagnostics/export | Generate a bounded redacted support artifact |

All pagination cursors are opaque, validated, and bound to the query scope. Do not accept arbitrary DynamoDB keys or bucket paths from the browser. Signed URL requests resolve authorized canonical artifact IDs server-side.

### 19.3 Render request example

~~~json
{
  "assetId": "01ASSET",
  "profileId": "economy-gpu",
  "profileVersion": 1,
  "blenderVersion": "release-catalog-version",
  "frameSelection": {"start": 1, "end": 100, "step": 1},
  "overrides": {"resolutionPercentage": 100, "samples": 128, "format": "PNG"},
  "execution": {
    "framesPerTask": 5,
    "maxAdmittedTasks": 4,
    "maxAttempts": 3,
    "attemptRuntimeSeconds": 3600,
    "fallbackProfile": null
  },
  "retention": {"outputsDays": 30}
}
~~~

Return a durable job ID and status URL. Do not return a Batch ID as the application's primary job identity.

## 20 Results and archive handling

Individual downloads are presigned GETs for exact canonical object versions. Generate links on demand and refresh them when expired. Use a bounded validity period, for example 15 minutes, subject to signer credential lifetime. Do not persist signed URLs as artifacts.

The output manifest lists expected frames, committed frames, missing frames, configDigest, source identity, exact object versions, checksums, and provenance. A partial job's manifest must identify gaps. Do not return a directory listing as a substitute for canonical selection.

Prepare archive is an explicit asynchronous operation using the utility queue and the same admission/attempt accounting. It pins source-job retention, resolves a frozen selected-frame manifest, and streams a ZIP64 archive to multipart S3 upload where feasible. Do not assemble a large archive in Lambda or the browser's memory.

Start with a 20 GiB archive limit and bounded file count, both validated against utility scratch and runtime. If streaming implementation cannot prove bounded resource use, use a smaller documented limit until it can. Large jobs remain downloadable as individual files with an output manifest; no false success for a truncated ZIP.

Archive preparation includes failed-part upload cleanup, checksum validation, cancellation, visible storage usage, and seven-day retention. Existing valid archives for the identical source manifest may be reused while retained. No movie encoding or audio synchronization is part of this operation.


## 21 IAM and execution security

### 21.1 Role boundaries

| Role | Required scope | Must not receive |
|---|---|---|
| API | Authorized App/Work reads, allowed metadata writes, upload/download signing, command sends | Fleet/role/network mutation, arbitrary Batch submission |
| Command processor | App/Work/coordination transactions, installation queues/definitions, specific PassRole, S3 control manifests | Account-wide infrastructure administration |
| Event reducer | Scoped queue consumption, Batch Describe, artifact metadata reads, canonical state transactions | Arbitrary role passing or fleet creation |
| Reconciler | Scoped discovery and repair, Batch describe/cancel/terminate, command sends | Unrelated queues/resources |
| Maintenance | Due-record queries and scoped object/version cleanup | New compute provisioning |
| EC2 instance role | ECS registration, image pulling, required logging/host services | Application data administration |
| Task execution role | Image pulls and logs needed by ECS/Fargate | User/API privileges |
| Worker job role | Source/control reads, attempt artifact writes, coordination reads/updates | App/Work writes, Batch submission, DeleteObject, broad S3 access |
| Deployment role/helper | Stack-scoped installation/bootstrap operations | Reusable credentials exposed to runtime clients |

PassRole permissions must name only the intended task/execution roles and applicable service conditions. Where an AWS action requires Resource "*", document the reason and restrict by conditions or installation scope where supported. Do not replace deliberate policies with AmazonS3FullAccess or AdministratorAccess.

Workers may read only installation input/control objects and write installation attempt prefixes. They do not delete canonical data. The control application writes results manifests and performs retention cleanup. Separate utility archive permissions where the archive task needs canonical source reads and archive writes.

### 21.2 Scene execution and host access

Treat .blend parsing as execution of complex native code. Disable file auto-run, reject unsupported executable add-ons, run nonroot, avoid privileged mounts, and use supported patched runtime images. These are baseline safeguards, not a complete untrusted-code sandbox.

Use IMDSv2 on EC2 hosts and validate the task credential path. A no-inbound security group does not prevent a compromised process from calling metadata endpoints or making allowed outbound requests. Keep the instance role limited and investigate host-network metadata exposure in the GPU smoke test. Strong adversarial isolation requires a separately designed execution model before opening registration.

Do not allow user-supplied IAM role ARNs, arbitrary container commands, environment variables with AWS credential names, image URLs, subnet IDs, or security group IDs through normal APIs.

### 21.3 Data protection and logging

Use S3 server-side encryption with S3-managed keys and DynamoDB default managed encryption initially. Customer-managed KMS keys are optional and must disclose their added permissions, operational steps, and costs. Require TLS and disable public bucket access.

Logs must redact authorization headers, tokens, passwords, full presigned URLs, and scene content. Do not log entire SDK requests containing sensitive data. A redacted support bundle includes resource identifiers only for the owner and is never automatically sent to another service or person.

Audit profile changes, admission changes, submissions, cancellation, fallback, deletion, and upgrades. Audit records identify the authenticated actor or system component, reason, resource, and prior/new revision.

## 22 Deployment packaging and installation

### 22.1 Developer and installer paths

Developers use TypeScript, a supported pinned Node runtime, a workspace package manager, AWS CDK, and Python tooling for workers. Normal installers use a published CloudFormation launch link or template. They should not need Ruby, Node, Docker, Terraform, or a local build to install the product.

The repository generates one main stack template with clear internal constructs for persistent data, web/authentication, control processing, and compute. Preserve stable logical IDs for data resources. Split into nested stacks only if measured template/resource limits require it.

The first supported region should be us-east-2, matching the legacy infrastructure, with a second region added after release distribution and compatibility testing. The deployment manifest explicitly lists supported regions; do not advertise every AWS region on the strength of service availability alone.

### 22.2 Release artifacts

Each immutable release includes:

- A versioned CloudFormation template for each supported region.
- Region-local Lambda code artifacts.
- Versioned static frontend assets.
- CPU/GPU worker image digests and a compatibility catalog.
- A small sample scene and expected semantic validation results.
- JSON Schemas/OpenAPI, migration metadata, and release notes.
- Checksums and documented artifact provenance.
- A list of minimum deployment permissions and expected cost-bearing resources.

The default distribution design is publisher-owned regional ECR repositories containing publicly distributable, immutable release images, pulled through authenticated cross-account access. Each installation's EC2 instance role or Fargate execution role receives the required ECR authentication and read permissions; the publisher repository policy permits release-image reads by installing accounts. No Docker Hub login, individual account enrollment, manual image copy, or end-user build is part of normal installation. AWS documents repository policies and the separate identity permission needed for GetAuthorizationToken; the exact broadly readable release policy and fresh-account pull must be proved at G03 before publication. [ECR repository policies](https://docs.aws.amazon.com/AmazonECR/latest/userguide/repository-policy-examples.html).

Publish images in every supported installation region, pin the regional digest in the release catalog, and retain published digests for supported releases. The publisher operates this small artifact-distribution dependency; document ownership, retention, release availability, and cost. An optional account-local mirror may be added for independent long-term availability, with automated copying and visible storage cost. If the default distribution fails its fresh-account gate, record a replacement release decision that preserves unattended installation; do not pass a manual image-build requirement to users.

Do not make a first pull through an unpopulated ECR pull-through cache a requirement for private endpoint mode. [ECR pull-through networking caveat](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html).

A deployment-only helper may upload small static files/configuration and seed metadata. It must be idempotent, bounded, and safe on CloudFormation retries. Do not use a single Lambda custom resource to build images, move multi-gigabyte image sets, or run a render. Large release preparation belongs in the publisher pipeline or an explicitly tracked installation job.

### 22.3 Normal installation process

1. User chooses a supported region and opens the release's Launch Stack link.
2. User supplies installation name, owner email, and a conservative capacity preset.
3. CloudFormation creates the dedicated network, storage, auth, API, queues, functions, and enabled Batch capabilities.
4. Bootstrap creates/resolves the owner identity, writes the installation configuration, and publishes runtime frontend configuration.
5. Stack outputs the CloudFront URL and setup status.
6. Owner signs in and sees read-only checks for roles, queues, image access, region, and quotas.
7. Owner explicitly starts the sample render.
8. The application reports a complete output and then observes capacity draining.

Default parameters should enable Fargate utility/CPU and both GPU purchase-model capabilities, with no active workers until work is admitted. An installation with unavailable GPU quota may still expose CPU mode, clearly marking GPU profiles unavailable. Do not silently replace a requested GPU render with CPU.

AWS account creation, billing setup, IAM consent, and quota approvals are external prerequisites. The installer should explain them clearly and deep-link the specific unresolved prerequisite. No promise of literal one-click operation in an unprepared account.

### 22.4 Frontend publication

Use a private frontend S3 bucket with CloudFront origin access control. The default CloudFront hostname removes custom DNS/certificate setup. SPA routing returns the application shell only for known navigation paths; missing assets must remain missing assets.

Generate a small public runtime configuration file containing API URL, Cognito pool/client/domain, installation display name, region, and release version. It contains no secret. Use short/no cache for runtime configuration and index HTML, immutable caching for content-hashed assets, and targeted invalidation at release.

Avoid dependency cycles among CloudFront callback URLs, Cognito clients, API CORS, and generated frontend configuration. Create the distribution independently, then dependent auth/API resources, then publish configuration.

### 22.5 Infrastructure settings and profiles

Changes to instance families, capacity envelopes, network mode, region support, AMI policy, or enabled compute capabilities go through a stack update. The UI can export desired configuration and explain that an infrastructure update is required. It does not invoke an unrestricted in-app infrastructure provisioner.

Runtime profile changes within the installed envelope take effect as new profile versions. Display the distinction between a profile resource request and installed fleet capacity in advanced settings.

## 23 Retention deletion and backups

### 23.1 Data retention contract

Input assets remain until explicitly deleted or their project is deleted. Completed job outputs expire 30 days after terminal completion by default. Archive output expires after seven days. Failed/cancelled jobs retain canonical partial results under their selected output-retention policy. Diagnostic orphan objects have a shorter cleanup policy after execution settlement.

The application is the authority for exact logical expiry. Do not apply a blanket S3 lifecycle rule that can delete a still-referenced canonical object based solely on its original creation date. Extending a job's retention must actually preserve its referenced object versions.

Use lifecycle policies initially for aborting abandoned multipart uploads and clearly disposable, unreferenced temporary objects. Enable versioning on the data bucket. Explicit cleanup must account for all relevant versions and delete markers; deleting only the current key does not reclaim retained versions.

### 23.2 References and pins

A job pins its input asset until the job's retained data is deleted. A retry job adopting prior frames pins the source job; an archive request pins its source job while needed. Pins are durable relationships with counters updated transactionally. Do not rely only on a counter that cannot be reconstructed.

Pinning a source job can retain more original output than the exact adopted subset. This is an accepted simplicity tradeoff for v1 and should be reflected in storage reporting. Fine-grained artifact reference counting can be added later if measured storage waste justifies it.

Retention extension updates application expiry and pin relationships. Cleanup rechecks authoritative pins immediately before deletion, using a deletion state/generation to block racing new references.

### 23.3 Cleanup algorithm

1. Query due expiry records in bounded pages.
2. Acquire a conditional deletion marker and verify no active executions or unresolved submissions.
3. Block new references, while preserving owner visibility of deletion progress.
4. Delete exact owned artifact versions in resumable batches, excluding pinned inputs/outputs.
5. Remove associated Work and coordination records in bounded pages.
6. Remove or release asset/source-job pins only after dependent artifacts no longer need them.
7. Mark the resource deleted and retain a small audit tombstone.
8. Retry partial cleanup safely after process failure.

Orphan discovery scans only known installation prefixes and execution records, with bounded continuation, after a grace period. Never delete an object merely because its S3 notification was not processed yet. Reconcile active attempts first.

DynamoDB TTL removes expired idempotency/event/tombstone records eventually. It is not the mechanism for timely user-data deletion or releasing admission slots.

### 23.4 Backups and restore

Enable DynamoDB point-in-time recovery for App and Work by default, with its storage-based cost disclosed. WorkerCoordination is transient and need not have PITR. Use S3 versioning and explicit retention; do not claim versioning protects against every privileged deletion.

A documented restore creates new tables from a chosen point, restores application configuration through controlled stack parameters or an import procedure, closes admission, and reconciles against current Batch executions and S3 object versions before reopening. Never restore old SUBMITTED rows and blindly submit them again.

The restore drill must include a job that completed after the database restore point, proving that output/provider reconciliation prevents duplicate rendering and preserves actual results.

### 23.5 Uninstall

The default stack deletion retains the data bucket, App/Work tables, and user pool or an explicitly exported identity recovery path. Document every retained resource and its continuing storage cost. Disable any automatic empty-bucket custom resource.

The owner first stops the farm and waits for executions to settle. Infrastructure deletion must handle queue/compute-environment ordering without depending on worker SSH. Complete data purge is a separate explicit action with an inventory of what will be removed.

A retained installation needs a supported adopt/import procedure using its original installationId and resource identifiers. Do not imply that redeploying a stack with the same friendly name automatically attaches retained resources.

## 24 Operations and diagnostics

### 24.1 Normal operation

The owner uploads scenes, selects profiles, reviews limits, submits jobs, downloads results, and occasionally updates the release. They should not routinely manage EC2 instances, ECS tasks, queue visibility timeouts, image tags, or database repairs.

A health summary distinguishes application availability, admission state, utility capability, GPU capability, queue health, and active execution health. A working API does not prove workers can pull images.

### 24.2 Required telemetry

Structured logs include requestId, installationId, runId, taskId, logical attempt, physical Batch ID, phase, duration, normalized error, and provider reason where available. Exclude high-cardinality identifiers from persistent metric dimensions unless justified.

Measure accepted jobs, preflight failures, submissions, ambiguous submissions, duplicate workers, time waiting for capacity, startup time, source download time, render time, upload time, confirmed frames, retries, output validation failures, cancellation latency, queue age, DLQ depth, and cleanup backlog.

Keep logs bounded and retention explicit. Avoid per-sample or per-pixel log events. Use application counters and ordinary logs for most diagnostics; a large managed tracing/analytics platform is not a release prerequisite.

Display links to the exact Batch job and CloudWatch log stream for the owner. Log retrieval must be paginated and rate-limited. A single click must not read the entire log history into Lambda.

### 24.3 Operating procedures

| Symptom | Application diagnosis and documented action |
|---|---|
| Job remains waiting | Show queue age, capacity status, quota hints, and Spot availability uncertainty; wait, hold, or opt into compatible fallback |
| Container never starts | Inspect ECR permissions, image digest, route/public IP, S3 endpoint policy, and runtime compatibility |
| Logs unavailable | Show logging-driver and role diagnostics without claiming the render has failed |
| Missing frames after provider success | Run settlement and known-prefix manifest reconciliation |
| Repeated memory failure | Stop automatic retry, show RAM/VRAM distinction, and create a new job with an appropriate profile |
| Stale heartbeat | Describe provider job and logs, then deliberately terminate/retry if necessary |
| DLQ has messages | Show count/age/error class; replay only through idempotent reducers after fixing the cause |
| Admission counter mismatch | Close admissions temporarily and recompute from unreleased authoritative tokens |
| Workers remain after all jobs settle | Inspect Batch drain state, min capacity, orphan jobs, and launch configuration |
| Upgrade interrupted | Keep admission closed if necessary, inspect stack events, resume/roll back via documented compatible release |
| Cleanup blocked | Show source/dependent retention pins and active execution references |
| Unknown physical submission | Preserve coordination fence and watch correlation identity; do not silently drop its accounting |

If an unresolved submission must be abandoned operationally, revoke its coordination eligibility first, preserve a watch record, and require an explicit operator acknowledgement of residual startup-cost uncertainty. A late-discovered physical job must exit without useful work and be terminated. Watch records remain in active reconciliation independently of terminal job display state until their bounded watch period expires.

### 24.4 Public cloud errors and user language

Separate AWS error details from user-facing explanations. Examples: "Waiting for Spot capacity; no frame has started" and "The scene exceeded the selected GPU memory" are useful. "RUNNABLE" or "ResourceInitializationError" alone are insufficient.

Do not promise a queue-wait upper bound or scale-down deadline controlled by AWS. Document observed behavior and alert on unexpectedly long waits. Exact drain timing is a release measurement.

## 25 Code organization and development workflow

### 25.1 Repository structure

Use these paths as a proposed structure; directories are listed as records rather than a generated scaffold:

| Path | Responsibility |
|---|---|
| apps/web | Static React application, routes, forms, queries, upload manager |
| apps/control | Lambda entry points and backend domain services |
| packages/contracts | JSON Schemas, TypeScript types, error codes, OpenAPI |
| packages/aws-adapters | Batch, DynamoDB, S3, SQS, Cognito boundary adapters |
| workers/blender | Python wrapper, trusted Blender drivers, image definitions |
| workers/contracts | Generated Python validation models or shared schema loading |
| infra | CDK constructs, synthesized release template tests, deployment helper |
| tools | Release packaging, compatibility validation, local diagnostic commands |
| fixtures/scenes | Small licensed/reproducible scenes and expected semantic results |
| docs | This plan, progress, decisions, installation, operations, release notes |

Do not overwrite the legacy Rails tree at the beginning. Introduce the replacement in a clear new directory or branch and keep build/test workflows distinct. Remove or archive legacy code only after acceptance and a deliberate cutover decision.

### 25.2 Dependency choices

Pin a currently supported Node runtime and Python runtime when implementation starts, along with package lockfiles and container base digests. Use AWS SDK for JavaScript v3 and boto3/botocore where appropriate. Select maintained validation, OIDC, UI query, and test libraries once and record their versions.

The implementation should not upgrade dependencies opportunistically in unrelated milestones. Changes to Blender, CUDA, AMIs, and image-processing libraries require compatibility fixture runs. A security patch may justify a focused exception, recorded with the affected release.

### 25.3 Local development

Provide one documented developer command for the web/API development environment and a separate worker smoke command. Use a small local or mocked repository adapter for fast UI/domain development, with explicit labels showing that AWS behavior is not emulated completely.

Use DynamoDB Local where useful for conditional/transaction tests, and real AWS integration tests for networking, IAM, Batch behavior, S3 notifications, and eventual consistency assumptions. Local emulators are not sufficient proof for these properties.

A developer sandbox has its own installationId, tags, limits, and cleanup procedure. Tests that allocate compute must specify a small workload, maximum time, cost envelope, and teardown. Never point tests at an existing user's production installation by default.

### 25.4 Implementation quality rules

Keep state transitions in named domain functions that enforce invariants, not distributed across controllers and event handlers. Adapter code owns SDK request shapes and transport classifications. UI code never reconstructs state from provider internals.

Use contract-generated validation in both languages where practical. Keep serialization examples in tests. Every asynchronous operation has a durable ID, a retry policy, a bounded execution unit, and a reconciliation path.

Write tests for meaningful behavior: authorization, race handling, conditional writes, output validation, network topology, and failures. Avoid tests that merely restate trivial getters or snapshot huge generated templates without asserting the relevant property.

## 26 Validation strategy

### 26.1 Required test layers

| Layer | Required coverage |
|---|---|
| Pure domain tests | Frame range/chunking, config inheritance, compatibility, state transitions, retry/fallback rules |
| Contract tests | API schemas, Python/TypeScript payload compatibility, error envelopes, schema version behavior |
| Repository tests | Conditional claims, canonical frame deduplication, cancellation race, admission transaction/release |
| Provider adapter tests | Correct Batch request shapes, pinned revisions, no implicit retries on ambiguous submission, pagination |
| Worker fixtures | CPU/GPU selection, exact outputs, nondefault resolution, missing dependency, invalid package, signals |
| Infrastructure assertions | No NAT/paid endpoints/ALB, no Lambda VPC attachment, zero EC2 minimum, private buckets, scoped roles |
| Real AWS integration | Cold image pull, utility/GPU tasks, events, logging, direct uploads, restart and cancellation |
| UI end to end | Install owner sign-in, upload/resume, submit, progress, partial results, retry, archive, stop |
| Upgrade and restore | Preserved identities/data, old active worker compatibility, closed admissions during recovery |

### 26.2 Failure injection matrix

| Test ID | Injection | Required result |
|---|---|---|
| V01 | Deliver the same frame manifest event repeatedly | One canonical frame and one counter increment |
| V02 | Deliver RUNNING after terminal provider observation | No state regression |
| V03 | Lose SubmitJob response after AWS accepts it | Reconcile physical job; no second useful worker |
| V04 | Force two physical jobs for one attempt | One claim winner; loser exits before scene download |
| V05 | Terminate worker after several frame uploads | Confirm uploaded frames, retry only missing frames |
| V06 | Cancel between admission and provider response | Discover and stop execution; no new canonical frames after cancellation |
| V07 | Kill planner mid-page | Deterministic retry; no duplicate/missing task definitions |
| V08 | Fail SQS send after durable API transaction | Reconciler dispatches the accepted resource |
| V09 | Return process exit zero with missing output | Job cannot become SUCCEEDED |
| V10 | Publish old-attempt artifacts after retry starts | No canonical overwrite |
| V11 | Remove permission for S3/ECR/logs individually | Actionable diagnosis; bounded retry and no runaway launches |
| V12 | Exhaust RAM, VRAM, or scratch | Correct classification and no automatic unapproved upsize |
| V13 | Expire presigned part URL mid-upload | Refresh and resume without restarting completed parts |
| V14 | Request deletion while active/referenced | Block or stage safely; preserve all required versions |
| V15 | Restore an older database snapshot | Reconcile existing jobs/results before resubmitting |
| V16 | Lower admission limits during execution | Existing work stays counted; new admissions stop |
| V17 | Crash during slot release or frame commit | Atomic invariant and safe retry |
| V18 | Interrupt archive multipart upload | Resume/fail cleanly and reclaim abandoned parts |
| V19 | Tamper with project/asset/job IDs and token type | Authorization denial with no information/URL leakage |
| V20 | Drain farm from cold-render test | No live jobs, no retained ephemeral public IPs, zero configured minimum |

### 26.3 First real network gate

Use a dedicated short-lived test installation with a cold worker and an uncached image. Verify utility and GPU paths separately. Record public-IP assignment, routes, S3/ECR layer access, coordination access, CloudWatch Logs, scene download, output upload, and teardown.

Test no inbound worker security-group rules. Verify there are no NAT gateways, paid interface endpoints, provisioned concurrency configurations, load balancers, or hidden persistent workers in the synthesized and deployed resource inventory.

Measure startup and drain time rather than asserting a fixed AWS guarantee. Record image bytes, download duration, render duration, and residual resources. This test must run before polishing the full UI.

### 26.4 Performance and cost experiments

Use at least three representative fixtures: a tiny scene dominated by startup, a moderate GPU scene, and a large source with multiple frames. Compare chunk sizes 1, 5, and 20 where the workload permits. Measure useful-render fraction, total time, duplicate scene downloads, interruption loss, and estimated billable instance usage.

Compare Economy GPU and Reliable GPU on the same scene without assuming one hardware family is universally fastest. CPU results are a supported option, not necessarily the cheapest completion path. Record numerical output tolerances where CPU/GPU behavior differs; do not require bitwise equality across unrelated hardware if Blender does not guarantee it.

Release defaults may change based on evidence, but update the profile version and decision record. Never change a queued job's frozen settings.

## 27 Implementation milestones

### M00 Establish the replacement foundation

Dependencies: none.

Tasks: inspect current main and AGENTS.md instructions; preserve the reviewed legacy baseline; copy this plan into docs; create progress and decisions files; choose pinned supported runtimes; scaffold repository boundaries and contract validation; add inexpensive CI checks.

Deliverables: repository structure, documented local commands, schema/error-code skeleton, and initial decision log.

Acceptance: a new session can run the documented checks, identify the next milestone, and distinguish legacy from replacement code. No AWS deployment is required for this milestone.

### M01 Prove the worker and network path

Dependencies: M00.

Tasks: build one supported CPU/utility image and one GPU image; implement source download, explicit CPU/GPU selection, one-frame output, logs, and nonroot execution; create a minimal no-NAT Batch smoke stack with S3/DynamoDB gateways; run the sample from a cold start.

Deliverables: pinned image catalog entry, minimal infrastructure constructs, sample output, measured startup/drain notes, and teardown inventory.

Acceptance: V20 passes for utility and GPU paths; nondefault resolution is honored; no GPU fallback to CPU; no inbound ports; no NAT or paid interface endpoints. Stop and resolve networking/image failures before full application work.

### M02 Establish persistence and reliable work identity

Dependencies: M00; use M01 provider observations.

Tasks: implement App/Work/coordination schemas, scoped repositories, idempotency, admission tokens, worker claims, deterministic Batch submission identity, provider adapter, command/event queues, and reconciler.

Deliverables: state transition functions, schema fixtures, submission/reconciliation harness.

Acceptance: V01 through V04, V08, V10, V16, and V17 pass at the appropriate repository/integration layers. Counters cannot go negative or double-release.

### M03 Deliver owner access and immutable uploads

Dependencies: M00 and App schema from M02.

Tasks: Cognito owner bootstrap, HTTP API authorization, static frontend, project screens, multipart upload/resume/abort, source metadata/versioning, CORS, and initial asset deletion guards.

Deliverables: sign-in-to-upload application path and API contract.

Acceptance: V13 and V19 pass; browser can refresh/resume; no uploaded bytes traverse Lambda; upload alone launches no compute; unauthorized IDs cannot obtain URLs.

### M04 Complete preflight and one end to end render

Dependencies: M01, M02, M03.

Tasks: utility inspection, effective configuration freezing, deterministic planner, task request/response manifests, frame commit reducer, paginated job detail, and direct downloads.

Deliverables: upload-to-render-to-results vertical slice using one GPU profile and the CPU path.

Acceptance: sample animation completes with every frame accounted for; V07 and V09 pass; canonical progress is accurate; missing dependencies fail before fan-out; cold startup still succeeds.

### M05 Complete recovery and cost controls

Dependencies: M04.

Tasks: signal handling, partial-frame recovery, bounded logical retries, ambiguous submission recovery in the UI, cancellation, emergency stop, HELD/resume, explicit compatible fallback, and retry-new-job adoption.

Deliverables: complete recovery experience and documented control limits.

Acceptance: V05, V06, V10 through V12, V14, V16, and V17 pass; Spot interruption does not lose already committed frames; fallback requires prior selection; no hidden resource expansion.

### M06 Complete profiles results and maintenance

Dependencies: M05.

Tasks: versioned profile editor within installed capabilities, PNG previews, output manifests, bounded archive preparation, retention pins, explicit cleanup, storage reporting, useful diagnostics, and support export.

Deliverables: complete owner workflow with outputs and lifecycle management.

Acceptance: V14 and V18 pass; archives are valid and bounded; expiration preserves referenced versions; delete/retry/recovery operations are resumable.

### M07 Package installation and upgrades

Dependencies: stable M01 through M06 contracts.

Tasks: publish regional CloudFormation and code/image artifacts, installation helper, default owner invitation, runtime frontend config, sample-render setup, upgrade compatibility checks, rollback procedure, retain-by-default uninstall, and adopt/restore documentation.

Deliverables: versioned installable release candidate.

Acceptance: a fresh installer can deploy without Docker/Node/Terraform builds; an existing installation upgrades without losing data or invalidating active jobs; V15 passes; all fixed-cost resource assertions pass.

### M08 Release validation and documentation

Dependencies: M07.

Tasks: run the full failure matrix, compatibility fixtures, performance/chunking experiments, fresh-account install, upgrade, restore, and drain audits; finalize documentation and known limitations.

Deliverables: release notes, supported matrix, evidence report, installation/operations guides, and final progress record.

Acceptance: all v1 gates pass or a limitation is explicitly removed from advertised scope. A blocking reliability defect cannot be waived merely to finish a UI milestone.

Do not estimate calendar dates until implementation capacity and deployment access are known. Milestones are deliverable gates, not time promises.

## 28 Upgrade and release process

Maintain separate versions for application release, API schema, worker protocol, profile schema, Blender adapter, and data schema. A release manifest states compatible ranges. Exact dependency versions and worker digests belong in the checked-in catalog.

Use expand-and-contract migrations. Add compatible fields/readers first, update writers, migrate in bounded resumable pages, and remove old behavior only after no active jobs depend on it. Long migrations run as tracked commands, not synchronous CloudFormation custom-resource work.

A routine upgrade procedure is:

1. Inspect active jobs and current release compatibility.
2. Preserve backups and generate a change set.
3. Close admission if the upgrade changes execution/schema assumptions.
4. Deploy compatible readers and new immutable definitions/images.
5. Update frontend and runtime configuration.
6. Run bounded migration/reconciliation.
7. Verify read-only health and an explicitly requested sample if needed.
8. Reopen admission and monitor errors.

Existing jobs continue to reference their original image digest and job-definition revision. Keep those artifacts until references are gone. A rollback cannot restore an old reader that cannot interpret newly written data; document the actual compatibility window.

AMI changes must be applied through supported Batch compute-environment updates or controlled replacement, not by editing Batch-managed underlying Auto Scaling resources. Host image updates are a release responsibility, even though Batch manages capacity. [Managed Batch environments](https://docs.aws.amazon.com/batch/latest/userguide/managed_compute_environments.html).

The publisher pipeline builds/scans images, executes semantic render fixtures, publishes immutable artifacts, synthesizes templates, verifies absence of forbidden cost-floor resources, and records provenance. Publishing or deploying an actual release is a separate action from authoring this plan.

## 29 Instructions for subsequent implementation sessions

At the start of a session:

1. Read repository instructions, docs/implementation-plan.md, docs/progress.md, and relevant decisions.
2. Inspect the actual branch, uncommitted changes, and completed milestone evidence.
3. Select the earliest incomplete milestone whose dependencies are satisfied.
4. Identify the contracts/invariants being changed and keep work bounded to a reviewable slice.
5. Recheck only current external constraints relevant to that slice; do not redesign the entire stack by default.

During implementation:

- Follow T1 through T4 and I01 through I12.
- Preserve user-owned changes and live data.
- Keep infrastructure mutations separate from pure local work and follow the session's actual authorization.
- Do not assume this document authorizes deploying billable resources or deleting existing environments.
- Use test evidence for the exact code/image/template revision being proposed.
- Resolve routine implementation details autonomously; record consequential architecture departures.
- Do not add a service because it is familiar if the existing architecture already covers the requirement.
- Do not silently trade correctness for simpler demo behavior.

At the end of a session, update docs/progress.md with:

~~~text
Current milestone
Implemented behavior
Changed contracts and decisions
Commit or branch reference
Checks run and results
AWS resources created or still running
Known defects and unresolved risks
Exact next implementation step
Required external access or user decision
~~~

No credentials, tokens, or presigned URLs belong in the handoff. Include resource IDs only when useful and appropriate to the repository's visibility.

A milestone is complete only when its deliverables and acceptance evidence exist. A passing unit suite does not substitute for a required cold AWS run, and a successful sample does not substitute for failure/recovery tests.

## 30 Validation gates and unresolved choices

These choices are intentionally bounded. Their existence is not a reason to postpone the rest of the implementation.

| Gate | Decision to resolve | Default direction | Required evidence |
|---|---|---|---|
| G01 | Exact Blender versions and image digests | One tested supported version first; expand later | CPU/GPU fixtures, CLI help verification, version-specific driver tests |
| G02 | GPU families and AMI/driver pair | Tested NVIDIA x86 instances in us-east-2 | Cold image pull and real Cycles render |
| G03 | Publisher image distribution | Publisher regional ECR with authenticated cross-account reads | Fresh-account access without developer credentials or account enrollment |
| G04 | Network public-IP behavior | Public EC2 instances and Fargate assignment enabled | Deployed ENI/routes plus successful cold task |
| G05 | Default chunk size | Five frames initially | Workload experiments in section 26 |
| G06 | Large scenes and archives | 20 GiB compressed input/archive limit initially | Disk/memory/timeout and multipart recovery tests |
| G07 | Cognito product tier and invitation behavior | Lowest suitable tier and one owner | Fresh-account bootstrap, login, token scope, password recovery |
| G08 | Worker coordination race behavior | Conditional claims and terminal-before-retry | Duplicate launch, stale heartbeat, and cancellation injections |
| G09 | Retained-resource adoption | Explicit import/adoption procedure | Uninstall-with-retention then recovery drill |
| G10 | Trusted-team support | Deferred beyond single-owner v1 | Authorization model and worker trust review |
| G11 | Private endpoints or IPv6 egress | Optional later deployment profiles | Exact dependency/cost inventory and cold-start proof |
| G12 | Legacy data migration | No migration assumed | User confirmation of live data and a reviewed export/import plan |

Do not ship placeholders for G01 through G09 as if they were tested support. Complete the relevant gate before advertising the feature. G10 through G12 can remain outside v1 if clearly documented.

## 31 Final acceptance checklist

The first release is ready when the following are all true:

- A fresh owner can install from published artifacts with a short, documented setup path.
- The default template has no NAT gateway, paid interface endpoint, persistent application host, database host, load balancer, or nonzero minimum worker capacity.
- Lambda control functions have no worker-VPC attachment.
- Workers can pull an uncached image, claim work, render, log, publish outputs, and terminate with no inbound ports.
- CPU and GPU profiles select the intended device and pin compatible software.
- Input/source versions and effective job settings are immutable.
- Upload interruption, provider response loss, duplicate events, duplicate physical jobs, worker interruption, and cancellation races are covered by evidence.
- Every successful job has every expected canonical frame, a valid output manifest, and settled executions.
- Retry and fallback behavior is bounded and visible.
- Cost controls make no unsupported hard-budget promise.
- Cleanup preserves referenced object versions and removes abandoned multipart uploads.
- Upgrade, rollback compatibility, backup restore, and retain-by-default uninstall are documented and exercised.
- Operating diagnostics tell an owner what action to take without routine SSH.
- The progress file identifies the exact tested release revision and any excluded features.

## 32 Reference notes

The preceding URLs are primary sources for AWS behavior and repository observations. Product defaults, state algorithms, table design, API routes, and milestone choices are design decisions in this document. They are not claims that AWS supplies these application-level guarantees.

Additional implementation references to verify against pinned versions:

- [AWS Batch job events](https://docs.aws.amazon.com/batch/latest/userguide/batch_job_events.html)
- [AWS Batch retries](https://docs.aws.amazon.com/batch/latest/userguide/job_retries.html)
- [AWS Batch timeouts](https://docs.aws.amazon.com/batch/latest/userguide/job_timeouts.html)
- [AWS Batch SubmitJob](https://docs.aws.amazon.com/batch/latest/APIReference/API_SubmitJob.html)
- [AWS Batch ListJobs](https://docs.aws.amazon.com/batch/latest/APIReference/API_ListJobs.html)
- [DynamoDB gateway endpoints](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-ddb.html)
- [S3 multipart upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [S3 event delivery behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/notification-how-to-event-types-and-destinations.html)
- [DynamoDB transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html)
- [HTTP API JWT authorization](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-jwt-authorizer.html)

Blender command-line flags and version-specific Python behavior must be checked against the actual released binary and its matching official documentation. This plan does not treat the legacy renderer's CLI assumptions as authoritative.
