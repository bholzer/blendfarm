# Foundation review

Reviewer: independent review agent. Scope: M00 tooling, quality policy, lockfiles,
CI, and initial documentation. Reviewed 2026-09-13 before worker/infrastructure
integration was complete.

## Findings

1. **P2: Python nesting was not enforced.** Stable Ruff `PL` rules did not enable
   preview-only `PLR1702`; six nested loops passed. Required fix: explicitly enable
   and configure nesting enforcement, with a policy test that rejects it.
2. **P2: Some Python roots were outside the quality gate.** Mypy covered only
   workers, and Ruff omitted fixtures. Required fix: include worker code, smoke
   tooling, and fixture generation in the appropriate type/lint/format checks.
3. **Resolved during review:** the original mypy configuration pointed at a
   nonexistent contracts directory. It was corrected to the actual module layout.

The implementation agent fixed both findings. The reviewer independently
verified four passing policy tests, including excessive nesting, and confirmed
repository-wide Ruff/mypy discovery includes source, smoke tools, fixture
generation, and tests while excluding dependencies and build output. No findings
remain from this scoped configuration review. Aggregate validation remains
separate while other workstreams are incomplete.

## Verified independently

- Existing quality-policy tests execute the actual linters and pass.
- The installed dependency graph is consistent.
- The pinned TypeScript compiler is inside typescript-eslint's supported range.
- The contract generation drift check passes offline.
- Pinned GitHub Actions commit IDs resolve to their official repositories.
- CI uses read-only repository permissions, does not persist checkout credentials,
  and does not deploy or provision AWS credentials.
- The CDK declaration incompatibility is reproducible. The documented
  infrastructure-only `skipLibCheck` exception keeps authored source strict.

No remote CI execution or AWS validation was performed during this review.
