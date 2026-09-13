import { aws_batch as batch, Stack } from 'aws-cdk-lib';
import type { Construct } from 'constructs';
import type { SmokeData } from './data.js';
import type { SmokeParameters } from './parameters.js';
import type { SmokeRoles } from './roles.js';

function container(
  data: SmokeData,
  roles: SmokeRoles,
  config: SmokeParameters,
  region: string,
): Omit<batch.CfnJobDefinition.ContainerPropertiesProperty, 'image'> {
  return {
    jobRoleArn: roles.worker.roleArn,
    executionRoleArn: roles.execution.roleArn,
    user: '10001:10001',
    command: [
      '--manifest-bucket',
      'Ref::manifestBucket',
      '--manifest-key',
      'Ref::manifestKey',
      '--manifest-version',
      'Ref::manifestVersion',
      '--manifest-sha256',
      'Ref::manifestSha256',
    ],
    environment: [
      { name: 'BF_COORDINATION_TABLE', value: data.coordination.tableName },
      { name: 'BLENDFARM_INSTALLATION_ID', value: config.installationId },
      { name: 'BF_SCRATCH_ROOT', value: '/scratch' },
      { name: 'AWS_REGION', value: region },
    ],
    logConfiguration: {
      logDriver: 'awslogs',
      options: {
        'awslogs-group': data.logGroup.logGroupName,
        'awslogs-region': region,
        'awslogs-stream-prefix': 'worker',
      },
    },
  };
}

export interface SmokeDefinitions {
  readonly utility: batch.CfnJobDefinition;
  readonly cpu: batch.CfnJobDefinition;
  readonly gpu: batch.CfnJobDefinition;
}

export function jobDefinitions(
  scope: Construct,
  data: SmokeData,
  roles: SmokeRoles,
  config: SmokeParameters,
): SmokeDefinitions {
  const base = container(data, roles, config, Stack.of(scope).region);
  const fargate = (id: string, cpu: number): batch.CfnJobDefinition =>
    new batch.CfnJobDefinition(scope, id, {
      type: 'container',
      platformCapabilities: ['FARGATE'],
      retryStrategy: { attempts: 1 },
      timeout: { attemptDurationSeconds: 900 },
      containerProperties: {
        ...base,
        image: config.cpuImage,
        resourceRequirements: [
          { type: 'VCPU', value: String(cpu) },
          { type: 'MEMORY', value: '8192' },
        ],
        ephemeralStorage: { sizeInGiB: 100 },
        networkConfiguration: { assignPublicIp: 'ENABLED' },
        fargatePlatformConfiguration: { platformVersion: '1.4.0' },
        runtimePlatform: { cpuArchitecture: 'X86_64', operatingSystemFamily: 'LINUX' },
      },
    });
  const gpu = new batch.CfnJobDefinition(scope, 'GpuRenderDefinition', {
    type: 'container',
    platformCapabilities: ['EC2'],
    retryStrategy: { attempts: 1 },
    timeout: { attemptDurationSeconds: 900 },
    containerProperties: {
      ...base,
      image: config.gpuImage,
      privileged: false,
      resourceRequirements: [
        { type: 'VCPU', value: '4' },
        { type: 'MEMORY', value: '12288' },
        { type: 'GPU', value: '1' },
      ],
    },
  });
  return { utility: fargate('UtilityDefinition', 2), cpu: fargate('CpuRenderDefinition', 4), gpu };
}
