# Quality policy

After `npm ci` and `uv sync --locked`, run `npm run check`. Checks use installed, locked dependencies; they do not contact AWS or install packages. Python commands explicitly use uv offline mode.

The aggregate command runs ESLint, Ruff, Prettier, strict TypeScript and mypy checks, behavior tests in each implemented workspace, shared contract generation drift checks, and smoke-stack synthesis. A failed stage stops the command. Packages that only reserve future application boundaries have no pretend build or test scripts.

TypeScript uses the type-aware strict and stylistic typescript-eslint presets, explicit return types, exhaustive switches, type-only imports, and no unhandled promises or unsafe `any` operations. Strict compiler checks include exact optional properties, unchecked index handling, implicit returns, and unused bindings. Dependency declarations are checked by default. Infrastructure alone skips declaration checking because the pinned CDK declarations conflict with exact optional properties; its source remains strictly checked.

Production JavaScript and TypeScript functions are limited to cyclomatic complexity 10, nesting depth 3, four parameters, 70 nonblank/noncomment lines, and 30 statements. Test cases permit 120 lines and 50 statements to keep their setup and assertions together; complexity and nesting limits still apply.

Python uses Ruff formatting, common correctness/security/readability rules, cyclomatic complexity 10, nesting depth 3, five parameters, ten branches, six returns, and 50 statements. Nesting uses Ruff's explicitly selected preview rule `PLR1702`; other preview rules remain disabled. Tests permit assertions and explicit numerical expectations. Mypy runs in strict mode. Both tools discover Python throughout the repository, including fixtures, operational tools, and tests, while excluding dependency and build directories. Blender's external `bpy` API must use a small, documented typing boundary rather than broadly disabling type checking.

The policy tests feed deliberately excessive code to the real linters. This verifies that branching and readability rules reject code instead of merely existing in a configuration file. Generated TypeScript is exempt from handwritten style rules; generation drift checks and TypeScript compilation still cover it.

Rules are guardrails for review, not a guarantee of readable design. Keep intentional exceptions narrow, state their reason at the boundary, and obtain review for policy changes. Refactor responsibilities before raising limits.
