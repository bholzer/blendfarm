import { createHash } from 'node:crypto';
import type { RenderConfiguration } from './render-configuration.generated.js';
import { validateDocument } from './validation.js';

function canonicalObject(value: object): string {
  if (Object.getPrototypeOf(value) !== Object.prototype) {
    throw new TypeError('Canonical documents require plain JSON objects.');
  }
  const entries = Object.entries(value);
  if (entries.some(([key]) => /[^\p{ASCII}]/u.test(key))) {
    throw new TypeError('Canonical configuration keys must be ASCII strings.');
  }
  entries.sort(([left], [right]) => (left < right ? -1 : Number(left > right)));
  return `{${entries.map(([key, item]: [string, unknown]) => `${JSON.stringify(key)}:${canonicalJson(item)}`).join(',')}}`;
}

/** Canonical configuration domain uses safe integers, UTF-8 strings, and sorted ASCII keys. */
export function canonicalJson(value: unknown): string {
  if (value === null || typeof value === 'boolean') return JSON.stringify(value);
  if (typeof value === 'string') {
    if (/[\uD800-\uDFFF]/u.test(value)) throw new TypeError('Invalid Unicode scalar value.');
    return JSON.stringify(value);
  }
  if (typeof value === 'number' && Number.isSafeInteger(value)) return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(',')}]`;
  if (typeof value === 'object') return canonicalObject(value);
  throw new TypeError('Canonical documents only support JSON values and safe integer numbers.');
}

export function configurationDigest(configuration: RenderConfiguration): string {
  const validated = validateDocument('render-configuration', configuration);
  return `sha256:${createHash('sha256').update(canonicalJson(validated), 'utf8').digest('hex')}`;
}
