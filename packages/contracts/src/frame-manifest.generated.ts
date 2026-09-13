/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */

export type Identifier = string;
export type Digest = string;
export type Frame = number;
export type SafePath = string;
export type VersionId = string;
export type Sha256 = string;

export interface FrameManifest {
  schemaVersion: 1;
  installationId: Identifier;
  runId: Identifier;
  taskId: Identifier;
  attempt: number;
  batchJobId: Identifier;
  configDigest: Digest;
  executionId?: Identifier;
  frame: Frame;
  /**
   * @minItems 1
   * @maxItems 2
   */
  artifacts:
    | ((
        | [
            {
              bucket: string;
              key: SafePath;
              versionId: VersionId;
              sha256: Sha256;
              bytes: number;
              role: 'primary';
              contentType: 'image/png' | 'image/x-exr' | 'image/jpeg';
              width: number;
              height: number;
            },
          ]
        | [
            {
              bucket: string;
              key: SafePath;
              versionId: VersionId;
              sha256: Sha256;
              bytes: number;
              role: 'primary';
              contentType: 'image/png' | 'image/x-exr' | 'image/jpeg';
              width: number;
              height: number;
            },
            {
              bucket: string;
              key: SafePath;
              versionId: VersionId;
              sha256: Sha256;
              bytes: number;
              role: 'preview';
              contentType: 'image/png' | 'image/x-exr' | 'image/jpeg';
              width: number;
              height: number;
            },
          ]
      ) &
        [unknown])
    | [unknown, unknown];
  renderSeconds: number;
  uploadSeconds: number;
  actualDevice?: ActualDevice;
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
