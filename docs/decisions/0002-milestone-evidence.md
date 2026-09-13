# ADR 0002: Keep the cold-worker gate explicit

Status: implementation sequencing decision, 2026-09-13.

M00 establishes the replacement foundation. M01 implements a candidate worker,
its wire contract, fixture generator, and a no-NAT smoke stack. Full application
work starts only after M01's required cold-start and drain evidence exists.

The initial execution environment had no Docker engine, Blender executable,
AWS CLI, configured AWS profile, or AWS credentials. That stage prepared a
concrete bounded test procedure and recorded local validation separately from
cloud acceptance.

Continuation on 2026-09-13 restored GitHub publication, an OrbStack Docker engine
with linux/amd64 execution, and authenticated access through the user-selected
`uo-sandbox-admin` AWS profile in `us-east-2`. Access permits read-only preparation;
it does not authorize billable deployment or deletion of existing environments.
The live test and its precise cleanup scope still require explicit authorization.

Do not mark M01 complete, certify a Blender/GPU/AMI combination, invent image
digests, or advertise a usable release until those checks actually pass. Missing
external access is a handoff dependency, not evidence of a successful experiment.

This protects all four tenets: the install path is proved before advertising it;
no-NAT cold-start and zero-minimum behavior receive real evidence; device and
resource choices are measured; operating instructions are based on observed
worker behavior.
