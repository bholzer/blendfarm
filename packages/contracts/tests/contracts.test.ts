import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import {
  canonicalJson,
  configurationDigest,
  ContractValidationError,
  loadTaskRequest,
  MAX_DOCUMENT_BYTES,
  validateDocument,
} from '../src/index.js';
import type { RenderConfiguration, SchemaName } from '../src/index.js';

interface FixtureCase {
  name: string;
  schema: SchemaName;
  valid: boolean;
  document: unknown;
}

function fixture(name: string): unknown {
  return JSON.parse(readFileSync(new URL(`../fixtures/${name}.json`, import.meta.url), 'utf8'));
}

const cases = fixture('validation-cases') as FixtureCase[];
for (const entry of cases) {
  await test(`shared fixture: ${entry.name}`, () => {
    if (entry.valid) {
      assert.equal(validateDocument(entry.schema, entry.document), entry.document);
    } else {
      assert.throws(() => validateDocument(entry.schema, entry.document), ContractValidationError);
    }
  });
}

await test('configuration digest matches the Python-shared serialization fixture', () => {
  const expected = fixture('canonical-configuration') as {
    configuration: RenderConfiguration;
    canonical: string;
    digest: string;
  };
  assert.equal(canonicalJson(expected.configuration), expected.canonical);
  assert.equal(configurationDigest(expected.configuration), expected.digest);
  const reordered = Object.fromEntries(Object.entries(expected.configuration).reverse());
  assert.equal(canonicalJson(reordered), expected.canonical);
});

await test('configuration changes alter its digest and operational fields are rejected', () => {
  const config = validateDocument('render-configuration', fixture('render-configuration.valid'));
  const modified = structuredClone(config);
  modified.devicePolicy = 'OPTIX';
  assert.notEqual(configurationDigest(config), configurationDigest(modified));
  assert.throws(() => validateDocument('render-configuration', { ...config, queueArn: 'queue' }));
});

await test('wire decoding rejects oversized, invalid UTF-8, and malformed documents', () => {
  assert.throws(() => loadTaskRequest(new Uint8Array(MAX_DOCUMENT_BYTES + 1)));
  assert.throws(() => loadTaskRequest(new Uint8Array([0xff])));
  assert.throws(() => loadTaskRequest(Buffer.from('{')));
  const bytes = Buffer.from(JSON.stringify(fixture('render-task-request.valid')));
  assert.equal(loadTaskRequest(bytes).devicePolicy, 'CPU');
});

await test('unknown versions have a stable diagnostic without leaking request values', () => {
  const document = { schemaVersion: 2, secret: 'private-token' };
  assert.throws(
    () => validateDocument('render-task-request', document),
    (error: unknown) =>
      error instanceof ContractValidationError &&
      error.code === 'SCHEMA_VERSION_UNSUPPORTED' &&
      !error.message.includes('private-token'),
  );
});

await test('canonical serialization rejects nonportable numbers and non-JSON objects', () => {
  for (const value of [0.1, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1, undefined, new Date()]) {
    assert.throws(() => canonicalJson(value), TypeError);
  }
  assert.equal(canonicalJson({ zero: -0, unicode: 'café 🎨' }), '{"unicode":"café 🎨","zero":0}');
});

const canonicalCases = fixture('canonical-values') as { value: unknown; canonical: string }[];
for (const [index, entry] of canonicalCases.entries()) {
  await test(`shared canonical value: ${String(index)}`, () => {
    assert.equal(canonicalJson(entry.value), entry.canonical);
  });
}

const wireCases = fixture('wire-cases') as { name: string; dataBase64: string; code: string }[];
for (const entry of wireCases) {
  await test(`shared wire rejection: ${entry.name}`, () => {
    assert.throws(
      () => loadTaskRequest(Buffer.from(entry.dataBase64, 'base64')),
      (error: unknown) => error instanceof ContractValidationError && error.code === entry.code,
    );
  });
}

await test('nonfinite manifest values are invalid before serialization', () => {
  const frame = validateDocument('frame-manifest', fixture('frame-manifest.valid'));
  assert.throws(() => validateDocument('frame-manifest', { ...frame, renderSeconds: NaN }));
});
