import { CfnParameter, Fn, Stack } from 'aws-cdk-lib';
import type { Construct } from 'constructs';

export interface SmokeParameters {
  readonly installationId: string;
  readonly cpuImage: string;
  readonly gpuImage: string;
  readonly repositoryArns: string[];
  readonly gpuAmi: string;
  readonly gpuInstanceType: string;
}

function image(scope: Construct, name: string, account: string): { uri: string; arn: string } {
  const repository = new CfnParameter(scope, `${name}Repository`, {
    type: 'String',
    description: `Regional ECR repository containing the ${name} candidate image.`,
    allowedPattern: '[a-z0-9]+(?:[._/-][a-z0-9]+)*',
  }).valueAsString;
  const digest = new CfnParameter(scope, `${name}Digest`, {
    type: 'String',
    description: 'Exact image SHA-256 digest, without the sha256: prefix; no mutable tags.',
    allowedPattern: '[a-f0-9]{64}',
  }).valueAsString;
  return {
    uri: Fn.sub(
      '${Account}.dkr.ecr.${AWS::Region}.${AWS::URLSuffix}/${Repository}@sha256:${Digest}',
      {
        Account: account,
        Repository: repository,
        Digest: digest,
      },
    ),
    arn: Stack.of(scope).formatArn({
      service: 'ecr',
      account,
      resource: 'repository',
      resourceName: repository,
    }),
  };
}

export function parameters(scope: Construct): SmokeParameters {
  const installationId = new CfnParameter(scope, 'InstallationId', {
    type: 'String',
    allowedPattern: '[a-z][a-z0-9_-]{7,39}',
    description: 'Unique stable identifier for this isolated smoke installation.',
  }).valueAsString;
  const account = new CfnParameter(scope, 'PublisherAccountId', {
    type: 'String',
    allowedPattern: '[0-9]{12}',
    description:
      'Account publishing the two regional ECR images; cross-account reads must be authorized.',
  }).valueAsString;
  const cpu = image(scope, 'CpuImage', account);
  const gpu = image(scope, 'GpuImage', account);
  const gpuAmi = new CfnParameter(scope, 'GpuAmiId', {
    type: 'AWS::EC2::Image::Id',
    description:
      'Explicit x86_64 AL2023 ECS NVIDIA candidate AMI. Record driver/render evidence before certification.',
  }).valueAsString;
  const gpuInstanceType = new CfnParameter(scope, 'GpuInstanceType', {
    type: 'String',
    default: 'g5.xlarge',
    allowedValues: ['g5.xlarge', 'g6.xlarge'],
    description: 'Single-GPU candidate instance; selection is not proof of Blender compatibility.',
  }).valueAsString;
  return {
    installationId,
    cpuImage: cpu.uri,
    gpuImage: gpu.uri,
    repositoryArns: [cpu.arn, gpu.arn],
    gpuAmi,
    gpuInstanceType,
  };
}
