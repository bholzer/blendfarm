# Control application boundary

The Lambda control application starts in M02 using M01 provider observations. No handlers or application workflows are implemented here yet.

Named domain functions enforce state transitions and invariants. Transport handlers validate shared contracts, authenticate callers, and invoke domain operations. Provider request shapes belong in `packages/aws-adapters`. Control Lambdas remain outside the worker VPC.
