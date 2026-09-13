# Shared-contract review

Reviewer: independent review agent. Scope: JSON Schemas, generated TypeScript,
Python validation, canonical configuration digests, and shared fixtures.

## Findings and fixes

- **P2: trailing-newline acceptance differed.** Python's `$` regex semantics
  accepted values rejected by Ajv. Shared schemas now use strict portable end
  anchors, with malformed identifier/path/bucket/version cases in both suites.
- **P2: UTF-8 BOM handling differed.** Both decoders now reject a BOM under the
  same explicit wire policy.
- **P2: deeply nested JSON escaped normalized errors.** Python recursion failures
  now produce the stable contract-validation error; a shared malformed byte
  fixture covers the case.
- Canonical DEL-key encoding differed. Key serialization and a shared regression
  case now align the two languages.

Runtime schema validation remains authoritative for constraints that TypeScript
cannot completely express. The reviewer noted that generated artifact types
could be more specific about primary/preview MIME combinations; generation and
runtime validation must not be confused with equivalent guarantees.

The reviewer independently verified all listed fixes, 67 TypeScript and 75 Python
tests, and clean generated-contract drift. No blocking findings remain in this
scope. The final integration evidence records the aggregate verification. This
review does not claim real worker or AWS validation.
