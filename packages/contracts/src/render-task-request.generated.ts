/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */

export type Identifier = string;
export type Digest = string;
export type SafePath = string;
export type VersionId = string;
export type Sha256 = string;
/**
 * @minItems 1
 * @maxItems 10000
 */
export type Frames = [Frame, ...Frame[]];
export type Frame = number;
export type Semver = string;
export type DevicePolicy = 'CPU' | 'OPTIX' | 'OPTIX_WITH_CUDA_FALLBACK';

export interface RenderTaskRequest {
  schemaVersion: 1;
  installationId: Identifier;
  runId: Identifier;
  taskId: Identifier;
  attempt: number;
  configDigest: Digest;
  runKind: 'RENDER';
  taskKind: 'RENDER';
  source: S3Pointer;
  sceneEntry: SafePath;
  sceneName?: string;
  frames: Frames;
  blenderVersion: Semver;
  devicePolicy: DevicePolicy;
  render: RenderSettings;
  limits: Limits;
}
export interface S3Pointer {
  bucket: string;
  key: SafePath;
  versionId: VersionId;
  sha256: Sha256;
  bytes?: number;
}
export interface RenderSettings {
  engine: 'CYCLES';
  resolutionX: number;
  resolutionY: number;
  resolutionPercentage: number;
  samples: number;
  format: 'PNG' | 'OPEN_EXR';
}
export interface Limits {
  runtimeSeconds: number;
  scratchBytes: number;
  maxExpandedSourceBytes: number;
}
