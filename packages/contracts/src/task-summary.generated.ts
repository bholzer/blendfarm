/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */

export type TaskSummary = {
  schemaVersion: 1;
  installationId: Identifier;
  runId: Identifier;
  taskId: Identifier;
  attempt: number;
  batchJobId: Identifier;
  configDigest: Digest;
  executionId?: Identifier;
  taskKind: 'RENDER';
  outcome: Outcome;
  /**
   * @maxItems 10000
   */
  frameManifests: S3Pointer[];
  actualDevice?: ActualDevice;
  error?: WorkerError;
};
export type Identifier = string;
export type Digest = string;
export type Outcome =
  | 'SUCCESS'
  | 'DUPLICATE_EXECUTION'
  | 'CANCELLED'
  | 'INVALID_SCENE'
  | 'INCOMPATIBLE_RUNTIME'
  | 'RESOURCE_EXHAUSTED'
  | 'TRANSIENT_IO'
  | 'RENDER_FAILED'
  | 'INTERNAL_WORKER_ERROR';
export type SafePath = string;
export type VersionId = string;
export type Sha256 = string;

export interface S3Pointer {
  bucket: string;
  key: SafePath;
  versionId: VersionId;
  sha256: Sha256;
  bytes?: number;
}
export interface ActualDevice {
  backend: 'CPU' | 'OPTIX' | 'CUDA';
  /**
   * @minItems 1
   * @maxItems 16
   */
  devices:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
export interface WorkerError {
  code:
    | 'DUPLICATE_EXECUTION'
    | 'CANCELLED'
    | 'INVALID_SCENE'
    | 'INCOMPATIBLE_RUNTIME'
    | 'RESOURCE_EXHAUSTED'
    | 'TRANSIENT_IO'
    | 'RENDER_FAILED'
    | 'INTERNAL_WORKER_ERROR';
  message: string;
  providerReason?: string;
}
