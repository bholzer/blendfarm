export { canonicalJson, configurationDigest } from './canonical.js';
export {
  assertSchemaVersion,
  ContractValidationError,
  loadTaskRequest,
  MAX_DOCUMENT_BYTES,
  parseRenderTaskRequest,
  SCHEMA_VERSION,
  validateDocument,
} from './validation.js';
export type { ContractDocuments, SchemaName, ValidationCode } from './validation.js';
export type {
  RenderTaskRequest,
  S3Pointer,
  RenderSettings,
  DevicePolicy,
  Limits,
} from './render-task-request.generated.js';
export type { RenderConfiguration } from './render-configuration.generated.js';
export type { FrameManifest } from './frame-manifest.generated.js';
export type { TaskSummary } from './task-summary.generated.js';
export type { ErrorEnvelope } from './error-envelope.generated.js';

import workerExitCodes from '../schemas/worker-exit-codes.json' with { type: 'json' };
export const WORKER_EXIT_CODES = Object.freeze(workerExitCodes);
export type WorkerOutcome = keyof typeof WORKER_EXIT_CODES;
