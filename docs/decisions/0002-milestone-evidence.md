# ADR 0002: Keep the cold-worker gate explicit

Status: implementation sequencing decision, 2026-09-13.

M00 establishes the replacement foundation. M01 implements a candidate worker,
its wire contract, fixture generator, and a no-NAT smoke stack. Full application
work starts only after M01's required cold-start and drain evidence exists.

This execution environment has no Docker engine, Blender executable, AWS CLI,
configured AWS profile, or AWS credentials. The user authorized implementation in
GitHub; they have not selected an AWS test account or authorized paid deployment.
The M01 implementation therefore prepares a concrete bounded test procedure and
records local validation separately from cloud acceptance.

Do not mark M01 complete, certify a Blender/GPU/AMI combination, invent image
digests, or advertise a usable release until those checks actually pass. Missing
external access is a handoff dependency, not evidence of a successful experiment.

This protects all four tenets: the install path is proved before advertising it;
no-NAT cold-start and zero-minimum behavior receive real evidence; device and
resource choices are measured; operating instructions are based on observed
worker behavior.
