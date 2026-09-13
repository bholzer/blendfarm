# Blendfarm rebuild

Read `docs/implementation-plan.md`, `docs/progress.md`, and the relevant decision
records before changing code. The plan defines the product contract. Follow T1–T4
and I01–I12, and record consequential departures in `docs/decisions`.

## Collaboration

The user requested an orchestrator with implementation subagents and recurring
independent review. Assign disjoint file ownership before agents begin. Coordinate
shared wire contracts before implementing consumers. The orchestrator integrates
the work and resolves review findings; agents must not commit or publish unrelated
changes. Run an independent review after each implementation stage, then rerun
the relevant checks after fixes.

## Delivery gates

Work in milestone dependency order. M01 requires real cold CPU and GPU renders,
network evidence, and a drain inventory before full application implementation.
Unit tests, synthesized templates, and mocked workers do not satisfy that gate.
Keep unproved compatibility entries explicitly unverified.

Do not deploy billable AWS resources, publish a release, change repository access,
or delete existing environments without authorization for that action. Preparing
code, tests, templates, a bounded smoke procedure, and review evidence is allowed.
Keep legacy `main` intact until a deliberate cutover.

## Quality

Use the pinned runtimes and lockfiles. Run the documented aggregate check before
handoff. Enforce strict typing, formatting, complexity, nesting, and readability
checks for TypeScript and Python. Refactor code that violates a meaningful limit;
do not disable a rule globally to make a check pass. Document narrow exceptions
where the integration boundary requires one.

Test meaningful behavior, including malformed contracts, claim races, immutable
object versions, explicit device selection, output validation, and infrastructure
cost constraints. Never describe mocked or static checks as live cloud evidence.
Keep runtime dependencies out of the render-time download path.

## Handoff

Update `docs/progress.md` with implemented behavior, exact checks and results,
review findings, unresolved risks, branch/commit references, resource inventory,
and the next concrete step. Do not include credentials or signed URLs.
