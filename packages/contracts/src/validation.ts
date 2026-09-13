import { readFileSync } from 'node:fs';
import { Ajv } from 'ajv';
import type { AnySchema, ErrorObject, ValidateFunction } from 'ajv';
import type { ErrorEnvelope } from './error-envelope.generated.js';
import type { FrameManifest } from './frame-manifest.generated.js';
import type { RenderConfiguration } from './render-configuration.generated.js';
import type { RenderTaskRequest } from './render-task-request.generated.js';
import type { TaskSummary } from './task-summary.generated.js';

export const SCHEMA_VERSION = 1;
export const MAX_DOCUMENT_BYTES = 1_048_576;

export interface ContractDocuments {
  'render-task-request': RenderTaskRequest;
  'render-configuration': RenderConfiguration;
  'frame-manifest': FrameManifest;
  'task-summary': TaskSummary;
  'error-envelope': ErrorEnvelope;
}

export type SchemaName = keyof ContractDocuments;
export type ValidationCode = 'SCHEMA_VERSION_UNSUPPORTED' | 'SCHEMA_VALIDATION_FAILED';

export class ContractValidationError extends Error {
  constructor(
    public readonly code: ValidationCode,
    message: string,
    public readonly issues: readonly string[] = [],
  ) {
    super(message);
    this.name = 'ContractValidationError';
  }
}

function readSchema(name: string): AnySchema {
  const file = new URL(`../schemas/${name}.schema.json`, import.meta.url);
  return JSON.parse(readFileSync(file, 'utf8')) as AnySchema;
}

const ajv = new Ajv({ allErrors: true, strict: true, strictRequired: false });
ajv.addSchema(readSchema('common'));
const validators: Record<SchemaName, ValidateFunction> = {
  'render-task-request': ajv.compile(readSchema('render-task-request')),
  'render-configuration': ajv.compile(readSchema('render-configuration')),
  'frame-manifest': ajv.compile(readSchema('frame-manifest')),
  'task-summary': ajv.compile(readSchema('task-summary')),
  'error-envelope': ajv.compile(readSchema('error-envelope')),
};

function describeIssue(issue: ErrorObject): string {
  return `${issue.instancePath || '/'}: ${issue.message ?? issue.keyword}`;
}

export function assertSchemaVersion(document: unknown): void {
  if (typeof document !== 'object' || document === null || !('schemaVersion' in document)) {
    throw new ContractValidationError('SCHEMA_VALIDATION_FAILED', 'schemaVersion is required.');
  }
  if (document.schemaVersion !== SCHEMA_VERSION) {
    throw new ContractValidationError('SCHEMA_VERSION_UNSUPPORTED', 'Unsupported schemaVersion.');
  }
}

export function validateDocument<Name extends SchemaName>(
  name: Name,
  document: unknown,
): ContractDocuments[Name] {
  if (!Object.hasOwn(validators, name)) {
    throw new ContractValidationError('SCHEMA_VERSION_UNSUPPORTED', 'Unknown document schema.');
  }
  if (name !== 'error-envelope') assertSchemaVersion(document);
  const validator = validators[name];
  if (!validator(document)) {
    throw new ContractValidationError(
      'SCHEMA_VALIDATION_FAILED',
      `Invalid ${name} document.`,
      validator.errors?.map(describeIssue) ?? [],
    );
  }
  return document as ContractDocuments[Name];
}

export function loadTaskRequest(bytes: Uint8Array): RenderTaskRequest {
  if (bytes.byteLength > MAX_DOCUMENT_BYTES) {
    throw new ContractValidationError('SCHEMA_VALIDATION_FAILED', 'Request exceeds 1 MiB.');
  }
  try {
    const text = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(bytes);
    const document: unknown = JSON.parse(text);
    return validateDocument('render-task-request', document);
  } catch (error) {
    if (error instanceof ContractValidationError) throw error;
    throw new ContractValidationError('SCHEMA_VALIDATION_FAILED', 'Request must be UTF-8 JSON.');
  }
}

export function parseRenderTaskRequest(document: unknown): RenderTaskRequest {
  return validateDocument('render-task-request', document);
}
