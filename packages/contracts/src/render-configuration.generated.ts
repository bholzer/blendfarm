/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */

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
export type Digest = string;
export type DevicePolicy = 'CPU' | 'OPTIX' | 'OPTIX_WITH_CUDA_FALLBACK';

export interface RenderConfiguration {
  schemaVersion: 1;
  source: S3Pointer;
  sceneEntry: SafePath;
  sceneName?: string;
  frames: Frames;
  blenderVersion: Semver;
  imageDigest: Digest;
  architecture: 'X86_64';
  devicePolicy: DevicePolicy;
  render: RenderSettings;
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
