import { aws_batch as batch, aws_ec2 as ec2 } from 'aws-cdk-lib';
import type { Construct } from 'constructs';
import type { SmokeNetwork } from './network.js';
import type { SmokeParameters } from './parameters.js';
import type { SmokeRoles } from './roles.js';

function launchTemplate(scope: Construct): ec2.CfnLaunchTemplate {
  return new ec2.CfnLaunchTemplate(scope, 'GpuLaunchTemplate', {
    launchTemplateData: {
      metadataOptions: {
        httpTokens: 'required',
        httpPutResponseHopLimit: 1,
        httpEndpoint: 'enabled',
      },
      blockDeviceMappings: [
        {
          deviceName: '/dev/xvda',
          ebs: { volumeSize: 120, volumeType: 'gp3', encrypted: true, deleteOnTermination: true },
        },
      ],
      // Omit NetworkInterfaces: preserve the public subnet's auto-assigned IPv4 behavior.
    },
  });
}

function environment(
  scope: Construct,
  id: string,
  resources: batch.CfnComputeEnvironment.ComputeResourcesProperty,
  network: SmokeNetwork,
): batch.CfnComputeEnvironment {
  const result = new batch.CfnComputeEnvironment(scope, id, {
    type: 'MANAGED',
    state: 'ENABLED',
    computeResources: resources,
    replaceComputeEnvironment: false,
    updatePolicy: { terminateJobsOnUpdate: false, jobExecutionTimeoutMinutes: 15 },
  });
  result.addResourceDependency(network.attachment);
  return result;
}

function queue(
  scope: Construct,
  id: string,
  compute: batch.CfnComputeEnvironment,
): batch.CfnJobQueue {
  return new batch.CfnJobQueue(scope, id, {
    priority: 1,
    state: 'ENABLED',
    computeEnvironmentOrder: [{ order: 1, computeEnvironment: compute.ref }],
  });
}

export interface SmokeCompute {
  readonly fargateQueue: batch.CfnJobQueue;
  readonly gpuSpotQueue: batch.CfnJobQueue;
  readonly gpuOnDemandQueue: batch.CfnJobQueue;
  readonly environments: batch.CfnComputeEnvironment[];
}

export function computeResources(
  scope: Construct,
  network: SmokeNetwork,
  roles: SmokeRoles,
  config: SmokeParameters,
): SmokeCompute {
  const common = {
    subnets: network.subnetIds,
    securityGroupIds: [network.securityGroupId],
    maxvCpus: 16,
  };
  const fargate = environment(scope, 'FargateEnvironment', { ...common, type: 'FARGATE' }, network);
  const template = launchTemplate(scope);
  const gpu = {
    ...common,
    minvCpus: 0,
    desiredvCpus: 0,
    instanceTypes: [config.gpuInstanceType],
    instanceRole: roles.instanceProfile.attrArn,
    ec2Configuration: [{ imageType: 'ECS_AL2023_NVIDIA', imageIdOverride: config.gpuAmi }],
    launchTemplate: { launchTemplateId: template.ref, version: template.attrLatestVersionNumber },
    updateToLatestImageVersion: false,
    tags: { 'blendfarm:installation-id': config.installationId },
  };
  const spot = environment(
    scope,
    'GpuSpotEnvironment',
    { ...gpu, type: 'SPOT', allocationStrategy: 'SPOT_PRICE_CAPACITY_OPTIMIZED' },
    network,
  );
  const onDemand = environment(
    scope,
    'GpuOnDemandEnvironment',
    { ...gpu, type: 'EC2', allocationStrategy: 'BEST_FIT_PROGRESSIVE' },
    network,
  );
  return {
    fargateQueue: queue(scope, 'FargateQueue', fargate),
    gpuSpotQueue: queue(scope, 'GpuSpotQueue', spot),
    gpuOnDemandQueue: queue(scope, 'GpuOnDemandQueue', onDemand),
    environments: [fargate, spot, onDemand],
  };
}
