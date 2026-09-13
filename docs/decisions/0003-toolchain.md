# ADR 0003: One locked quality workflow

Status: accepted for the foundation, 2026-09-13.

Use TypeScript for application, contracts, and infrastructure, with Python for
Blender integration. npm workspaces and uv lock the dependency graphs. Exact
versions live in the runtime files, `package.json`, `package-lock.json`,
`pyproject.toml`, and `uv.lock`; these files are authoritative.

The toolchain uses strict TypeScript, type-aware ESLint, Prettier, Ruff, mypy, and
behavior tests. TypeScript's pinned version must remain inside the supported
range of typescript-eslint; choosing a newer unsupported compiler is not an
upgrade until the parser supports it.

The infrastructure workspace uses `skipLibCheck` because the pinned CDK's
declarations fail `exactOptionalPropertyTypes`. This exception skips checking
dependency declaration files only in that workspace; strict checking remains on
for authored infrastructure code. Other workspaces retain declaration checks.
Revisit the exception when the CDK dependency changes.

Complexity and readability checks cover branches, nesting, function size, and
parameter counts. These checks catch maintainability problems but do not prove
that code is beautiful or correct; separate reviews assess naming, boundaries,
failure handling, and test quality.

GitHub Actions runs the same locked commands as local development and uses pinned
action commit SHAs. Routine changes do not opportunistically upgrade dependencies.
Blender, base images, CUDA, and GPU AMIs have a separate compatibility gate.

This affects developer tooling only. It adds no installed service or idle compute
cost. End users still consume future prebuilt release artifacts.
