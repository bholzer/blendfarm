import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import test from 'node:test';
import { ESLint } from 'eslint';

const eslint = new ESLint();

test('the production JavaScript policy rejects excessive branching', async () => {
  const branches = Array.from(
    { length: 12 },
    (_, index) => `if (value === ${String(index)}) { return ${String(index)}; }`,
  );
  const code = `export function classify(value) { ${branches.join('\n')} return -1; }`;
  const results = await eslint.lintText(code, { filePath: 'tools/quality/fixture.mjs' });
  assert.ok(
    results.flatMap((result) => result.messages).some((item) => item.ruleId === 'complexity'),
  );
});

test('the production JavaScript policy rejects wide interfaces and nested ternaries', async () => {
  const code = `export function classify(a, b, c, d, e) { return a ? b : c ? d : e; }`;
  const results = await eslint.lintText(code, { filePath: 'tools/quality/fixture.mjs' });
  const ruleIds = new Set(results.flatMap((result) => result.messages.map((item) => item.ruleId)));
  assert.ok(ruleIds.has('max-params'));
  assert.ok(ruleIds.has('no-nested-ternary'));
});

/** @param {string} code */
function lintPython(code) {
  const result = spawnSync(
    'uv',
    [
      'run',
      '--locked',
      '--offline',
      'ruff',
      'check',
      '--output-format',
      'json',
      '--stdin-filename',
      'tools/quality/fixture.py',
      '-',
    ],
    { encoding: 'utf8', input: code },
  );
  assert.ifError(result.error);
  assert.equal(result.status, 1, result.stderr);
  return result.stdout;
}

test('the production Python policy rejects excessive branching', () => {
  const branches = Array.from(
    { length: 12 },
    (_, index) => `    if value == ${String(index)}:\n        return ${String(index)}`,
  );
  const code = `def classify(value: int) -> int:\n${branches.join('\n')}\n    return -1\n`;
  const diagnostics = lintPython(code);
  assert.match(diagnostics, /"code": "C901"/u);
  assert.match(diagnostics, /"code": "PLR0912"/u);
});

test('the production Python policy rejects excessive nesting', () => {
  const code = [
    'def classify(value: int) -> int:',
    '    if value > 0:',
    '        if value < 10:',
    '            if value != 3:',
    '                if value != 5:',
    '                    return value',
    '    return 0',
    '',
  ].join('\n');
  assert.match(lintPython(code), /"code": "PLR1702"/u);
});
