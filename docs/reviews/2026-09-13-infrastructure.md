# Infrastructure and smoke review

Reviewer: separate independent infrastructure review agent. Scope: `infra`,
`tools/smoke`, and the network smoke procedure.

## Findings resolved

- **Corrupt output acceptance:** the collector accepted a 24-byte PNG header with
  dimensions and a matching checksum despite having no image data. It now checks
  integrity and decodes all bounded pixels. The rejection regression passes.
- **Incomplete provider verification:** the collector ignored a mismatched local
  provider job, definition revision, and failed status. It now obtains fresh Batch
  evidence and verifies job ID, name, queue, revision, manifest parameters, tags,
  and the pinned image. Outputs from incomplete/failed executions are explicitly
  labelled partial evidence.

The reviewer independently rechecked both fixes. No blocking findings remain in
this scope.

## Verified

- Five CDK assertion tests, eight smoke behavior tests, and infrastructure type
  checking pass.
- The template has no NAT gateway, paid interface endpoints, inbound worker
  rules, nonzero worker minimum, ALB, or Elastic IP.
- Worker data permissions and installation prefixes match the wire contract.
- Submission/cancellation logic preserves ambiguous and stopping state, bounds
  retries, and checks execution correlation before adoption.
- The runbook distinguishes collected artifact observations from canonical
  application results and manual cold-start/drain evidence.

No AWS resources were deployed. No live network, GPU, image-pull, or drain test is
claimed by this review.
