import { readFile, writeFile } from 'node:fs/promises';
import { compile } from 'json-schema-to-typescript';

const root = new URL('../', import.meta.url);
const common = JSON.parse(await readFile(new URL('schemas/common.schema.json', root), 'utf8'));
const schemaNames = [
  'render-task-request',
  'render-configuration',
  'frame-manifest',
  'task-summary',
  'error-envelope',
];

for (const name of schemaNames) {
  const schemaPath = new URL(`schemas/${name}.schema.json`, root);
  const source = await readFile(schemaPath, 'utf8');
  const localReferences = source.replaceAll(
    'https://blendfarm.dev/contracts/v1/common.schema.json#/definitions/',
    '#/definitions/',
  );
  const schema = JSON.parse(localReferences);
  schema.definitions = common.definitions;
  const flattened = JSON.parse(
    JSON.stringify(schema).replaceAll(
      'https://blendfarm.dev/contracts/v1/common.schema.json#/definitions/',
      '#/definitions/',
    ),
  );
  const generated = await compile(flattened, schema.title, {
    bannerComment:
      '/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */',
    style: { singleQuote: true, semi: true, trailingComma: 'all', printWidth: 100 },
  });
  const destination = new URL(`src/${name}.generated.ts`, root);
  if (process.argv.includes('--check')) {
    const current = await readFile(destination, 'utf8');
    if (current !== generated) throw new Error(`Stale generated contract: ${name}`);
  } else {
    await writeFile(destination, generated);
  }
}
