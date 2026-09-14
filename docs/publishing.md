# Publishing the rebuild branch

The rebuild is an orphan branch named `rebuild/serverless-v1`. Legacy `main`
is unchanged. The initial integration write failed with HTTP 403; access is now
restored. On 2026-09-13, `git push origin rebuild/serverless-v1` succeeded with
`Everything up-to-date`. GitHub's branch API returned
`725eb8bd67a080114df2c6062e0a2befe3176bc9`, matching the preserved local tip.
The [Quality workflow](https://github.com/bholzer/blendfarm/actions/runs/34783501761)
passed for that revision. Remote `main` still points to
`d8cd1de87eb2fb24325884bfc2ee4f6a1739b5e6`.

Publish subsequent reviewed commits on this branch without rewriting any branch:

```sh
git push origin rebuild/serverless-v1
```

Do not force-push or replace `main`. The orphan branch has unrelated history;
decide how to cut over only after the implementation plan's acceptance gates.

## Restoring a saved bundle

The handoff archive contains both the source tree and a self-contained Git bundle.
Use the bundle to retain commits and the branch identity:

```sh
git clone --branch rebuild/serverless-v1 blendfarm-rebuild.bundle blendfarm
cd blendfarm
git remote set-url origin https://github.com/bholzer/blendfarm.git
npm ci
uv sync --locked
npm run check
```

Install the pinned runtimes first. Verify the bundle with `git bundle verify`
from an initialized repository when needed. The bundle contains no AWS credentials
or authenticated Git remote configuration.

Publishing code and passing local checks do not authorize a paid AWS test or
certify M01. Follow the bounded worker/network smoke guide and record actual
evidence before advancing to dependent application work.

## Authorized M01 candidate publisher

The 2026-09-13 authorization separates two roles: `uo-production-admin` is the
publisher of the two exclusive candidate ECR repositories; `uo-sandbox-admin`
deploys and operates the dedicated smoke installation. Both use `us-east-2`.
Read-only STS observations confirm different accounts. Account bindings, raw
responses, timestamps, exact commands, policies and candidate configuration IDs
are deliberately kept in ignored `build/smoke/publisher/`, not this document.
The operator executing the smoke owns all AWS mutations; preparation agents do
not push, create, deploy, scan, submit or delete AWS resources.

The authorized continuation subsequently published initial and security-corrected
immutable revisions, verified regional manifests and cross-account layer reads,
and completed cold utility/CPU/GPU execution. Correcting inherited PCRE2 removed
six scanner findings per image; 34 remain, including four rated critical.
The trusted-fixture decision is not release clearance. See
[live review](reviews/2026-09-13-live-worker.md) and [progress](progress.md) for
exact execution, cleanup and remaining G03 scope. The preparation records below
remain historical; they are not evidence of an unexecuted test.

At preparation, both exact publisher repository names, `blendfarm-smoke-cpu` and
`blendfarm-smoke-gpu`, returned `RepositoryNotFoundException`. The publisher
registry used `BASIC` scanning with `AWS_NATIVE`, no scan rules and no replication
rules. These are time-bound observations, not reservations or proof of write
permission. Refresh before creating or pushing. Stop on an existing repository,
identity mismatch, access denial, or changed registry configuration; do not adopt
existing resources or reset account-wide settings.

### Candidate access is not the release distribution policy

`cpu-repository-policy.json` and `gpu-repository-policy.json` each grant only the
authorized sandbox account these authenticated pull actions on one exact
publisher repository:

- `ecr:BatchCheckLayerAvailability`
- `ecr:GetDownloadUrlForLayer`
- `ecr:BatchGetImage`

The account-root principal delegates to sandbox IAM-authorized identities; it is
neither anonymous access nor access limited to the root user. No wildcard
principal, image write, repository administration or `GetAuthorizationToken`
grant is included. The existing stack already gives its `TaskExecutionRole` and
`Ec2InstanceRole` those three actions on the two publisher repository ARNs.
Their separate IAM `ecr:GetAuthorizationToken` permission uses Resource `*`
because that authentication API has no repository-level resource support. The
worker job role does not pull images and receives no new ECR permissions.

The attached repository policy omits `Resource`, matching the
[SetRepositoryPolicy API example](https://docs.aws.amazon.com/AmazonECR/latest/APIReference/API_SetRepositoryPolicy.html).
The attachment to the exact repository supplies resource scope; this is not an
identity policy granting access to every repository. Live ECR rejected the
Resource-bearing requests and accepted the omitted-Resource form. Those attempts
did not isolate the cause: the successful CPU request also changed policy input
from file loading to inline JSON. This is not proof that ECR universally rejects
those resource fields. Keep the sandbox principal, three pull actions, and exact
account/repository command guards unchanged.

**This individually allowed test account is enrollment.** Successful sandbox
reads and cold Fargate/EC2 pulls establish only that tested account/role/image
path. They do not pass full **G03**, which requires fresh-account installation
without developer credentials or account enrollment. No public or broad-account
publisher policy is authorized here. A future release still needs an explicitly
reviewed no-enrollment distribution policy, publisher ownership/availability,
supported-region replication/publication, retained supported digests, and
vulnerability/license review. Do not quietly substitute this smoke policy for
the implementation plan's normal installer contract.

### Execute only the pinned candidates

`build/smoke/publisher/execution-plan.json` contains the exact per-image AWS/Docker
argv, immutable candidate tag, configuration IDs, local OCI digests and cleanup
account/region/name guards. `actualEcrDigest` is intentionally null at preparation:
the operator records observed regional digests after pushing, not guesses.
Keep execution receipts in `build/smoke/publisher/execution/` and the smoke resource
ledger. This is a bounded candidate procedure, not a release-building framework.

Before **every** publisher mutation, check STS against the account binding from
that ignored plan. These shell helpers keep profiles and the region explicit:

```sh
PLAN=build/smoke/publisher/execution-plan.json
PUBLISHER_ACCOUNT=$(jq -er '.publisher.account' "$PLAN")
SANDBOX_ACCOUNT=$(jq -er '.installer.account' "$PLAN")
REGION=$(jq -er '.publisher.region' "$PLAN")
REGISTRY=$(jq -er '.publisher.registry' "$PLAN")
publisher() {
  test "$(aws --profile uo-production-admin --region "$REGION" sts get-caller-identity \
    --query Account --output text)" = "$PUBLISHER_ACCOUNT" || return 1
  aws --profile uo-production-admin --region "$REGION" "$@"
}
sandbox() {
  test "$(aws --profile uo-sandbox-admin --region "$REGION" sts get-caller-identity \
    --query Account --output text)" = "$SANDBOX_ACCOUNT" || return 1
  aws --profile uo-sandbox-admin --region "$REGION" "$@"
}
test "$PUBLISHER_ACCOUNT" != "$SANDBOX_ACCOUNT"
publisher ecr get-registry-scanning-configuration
publisher ecr get-account-setting --name BASIC_SCAN_TYPE_VERSION
publisher ecr describe-registry
```

Execute one variant at a time (`cpu`, then `gpu`). Use the exact plan's `absence`
command: only `RepositoryNotFoundException` permits creation. The `create` command
sets immutable tags with no exclusions, AES256 encryption, `scanOnPush=false`
and installation/purpose tags. Save its response immediately and verify the
account, region, name, URI, creation time and settings before applying the exact
policy. A creation race or ambiguous response must be reconciled, not adopted.
Do not enable enhanced scanning, replication, signing or KMS for this test.

Before tagging or pushing, require the recorded source-to-image evidence in
`build/runtime-inputs/runtime-source-sha256.json` and `integration-summary.json`.
Refresh current runtime source hashes against that evidence; any difference
requires reviewed candidate correction, not an image silently rebuilt from the
current checkout. The preparation snapshot matched all 17 runtime source files.
`source-evidence.json` is that snapshot, not a replacement for the original
source-to-image comparison. Inspect the loaded local tag and configuration ID:
both must identify the pinned `linux/amd64`, `10001:10001` image. Then tag **by
configuration ID**, never by an unverified mutable local tag:

```sh
VARIANT=cpu
CONFIG_ID=$(jq -er --arg v "$VARIANT" '.images[] | select(.variant == $v) | .configId' "$PLAN")
DESTINATION=$(jq -er --arg v "$VARIANT" '.images[] | select(.variant == $v) | .destinationTag' "$PLAN")
docker image inspect "$CONFIG_ID"
docker image tag "$CONFIG_ID" "$DESTINATION"
docker image inspect "$DESTINATION"
```

Compare the destination's configuration ID again before `push`. Use
`get-login-password | docker --config "$OWNED_TEMP_DOCKER_CONFIG" login
--username AWS --password-stdin "$REGISTRY"` with the guarded `publisher` helper.
Create that private, test-owned Docker configuration directory outside evidence
artifacts. Before login, write a mode-0600 `config.json` with
`{"auths":{"<exact publisher registry>":{}}}` and no `credsStore` or
`credHelpers`. The nonempty `auths` map prevents Docker's automatic selection of
the shared macOS keychain helper; an empty directory or `credsStore:""` does not.
Confirm this file-backed path with an isolated fake-helper smoke before using a
real token. Disable shell tracing and never record tokens, authorization headers
or the authenticated Docker configuration. Push only the exact destination from
the plan; logout and remove only that owned temporary configuration afterward.
Do not disturb the operator's existing Docker credentials or local candidates.

### Recover and verify the actual regional digest

The local verified manifest uses
`application/vnd.oci.image.manifest.v1+json`. A Docker push can instead publish
`application/vnd.docker.distribution.manifest.v2+json`; the manifest bytes and
digest can differ while referencing the same pinned image configuration and
layers. Neither a local OCI digest nor a Docker configuration ID is proof of an
ECR image. [ECR format conversion](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-manifest-formats.html)
can occur on tag requests; a digest request does not translate the image.

1. Run the plan's `recoverActualDigest` command by the exact immutable tag. Save
   the full `describe-images` response and require exactly one image.
2. Use its observed `imageDigest` in both `publisherManifestByActualDigest` and
   `sandboxManifestByActualDigest`. Require no API failures, one image, correct
   account/repository/digest and schemaVersion 2. Accept only the documented
   Docker schema-2 or OCI single-image media types, not a manifest list/index.
3. SHA-256 the **exact UTF-8 `imageManifest` string** and compare it with the
   observed digest. Do not reserialize JSON or add a newline before hashing.
   Require the pinned `config.digest`, config size and layer count from the
   verified local OCI manifest. Record the actual ordered layer digests/sizes;
   Docker/OCI media-type spelling and compressed transport bytes can differ.
   Do not substitute compressed-layer equality for the loaded configuration and
   source pins. Require identical publisher/sandbox manifest bytes.
4. Use sandbox `batch-check-layer-availability` for the actual layer digests.
   The plan's layer-URL authorization command retains only `layerDigest` through
   `--query`, never the returned signed URL. This proves API authorization, not
   a complete layer download or permission under a task/host role.
5. Supply only the actual regional digests to CloudFormation, removing the
   `sha256:` prefix for the digest parameters. The already-authorized cold jobs
   must prove task-execution and EC2-host pulls. Do not add verification jobs or
   download entire ECR images to the workstation as an unpriced transfer test.

### No-added-scan-charge path and explicit gaps

AWS documents [native basic scanning at no additional cost](https://aws.amazon.com/about-aws/whats-new/2024/08/new-version-amazon-ecr-basic-scanning/).
The observed publisher configuration supports manual basic scanning without any
registry change. After pushing, the operator may use each plan entry's
`startOneBasicScan` once for its **actual digest**, then collect
`describe-image-scan-findings` with complete pagination. Basic scanning allows
one scan per image per 24 hours, including any scan-on-push; do not retry into
another scan or enable enhanced scanning as a fallback. Require terminal
`COMPLETE` before interpreting counts; retain failed, unsupported, stale or
unavailable findings as gaps.

[Debian 12 is listed as supported](https://docs.aws.amazon.com/inspector/latest/user/supported.html#supported-os-ecr).
[Basic scanning](https://docs.aws.amazon.com/AmazonECR/latest/userguide/image-scanning-basic.html)
provides OS vulnerability findings, not comprehensive Python-package, bundled
Blender dependency, source-code or license clearance. Findings require triage.
The no-added-scan-charge statement does not remove ECR storage or other smoke
costs; [same-region ECR service transfers are free](https://aws.amazon.com/ecr/pricing/),
whereas internet/cross-region downloads can be billed.

No local `trivy`, `grype` or `syft` executable was available on PATH during
preparation; none was installed or run, and no candidate/source was uploaded to
a third-party scanner. Local read-only artifact inspection collected metadata
and license notices from all 14 wheel inputs plus Blender's copyright notice,
bundled license overview and GPL/LGPL texts. Raw files and hashes are in
`license-metadata/` and `license-metadata-summary.json`. Their presence is
concrete provenance, **not legal clearance**, a complete SBOM, or a CVE scan.
Debian notices, every bundled dependency, source-distribution obligations and the
GPU host driver's licensing still require review before a supported release.

### Exact publisher cleanup

After smoke settlement and evidence preservation, delete only the two
test-created publisher repositories within the authorized 24-hour retention
window. Before each deletion, recheck publisher STS and compare the exact
repository ARN **and `createdAt`** with the saved creation receipt; inspect its
installation/purpose tags, policy and fully paginated image inventory. Only the
run's exact recorded tag/digest pairs are expected, including superseded revisions
when a reviewed correction required another immutable publication. Reconcile this
set against every successful publication receipt; an empty repository is valid
only after a failed push. Unexpected images, tags, policy changes or ownership
discrepancies stop cleanup for reconciliation.

The plan's `cleanupDeleteOnlyAfterGuards` commands use explicit registry ID,
region and exact repository name with `--force`; they remove the owned images
too. They are not safe without those guards. Preserve deletion receipts and
require `RepositoryNotFoundException` from each exact post-delete describe.
An access/network error is not proof of deletion. Never discover deletion
targets by prefix, delete similarly named sandbox repositories, or remove
account-level service-linked roles. Stack and retained sandbox-resource cleanup
remain the separate [network smoke procedure](network-smoke.md).
