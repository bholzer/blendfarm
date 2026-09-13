import { BootstraplessSynthesizer, CfnOutput, Stack, Tags } from 'aws-cdk-lib';
import type { IStackSynthesizer, StackProps } from 'aws-cdk-lib';
import type { Construct } from 'constructs';
import { computeResources } from './compute.js';
import { dataResources } from './data.js';
import { jobDefinitions } from './jobs.js';
import { workerNetwork } from './network.js';
import { parameters } from './parameters.js';
import { executionRoles } from './roles.js';

export class NetworkSmokeStack extends Stack {
  constructor(scope: Construct, id: string, props?: StackProps) {
    // CDK's bootstrapQualifier declaration conflicts with exactOptionalPropertyTypes.
    // BootstraplessSynthesizer implements this interface at runtime; keep the cast at this boundary.
    super(scope, id, {
      ...props,
      synthesizer: new BootstraplessSynthesizer() as IStackSynthesizer,
    });
    const config = parameters(this);
    Tags.of(this).add('blendfarm:installation-id', config.installationId);
    Tags.of(this).add('blendfarm:purpose', 'network-smoke');
    const data = dataResources(this);
    const network = workerNetwork(this, data);
    const roles = executionRoles(this, data, config);
    const compute = computeResources(this, network, roles, config);
    const definitions = jobDefinitions(this, data, roles, config);
    const outputs = {
      InstallationId: config.installationId,
      DataBucket: data.bucket.bucketName,
      CoordinationTable: data.coordination.tableName,
      WorkerLogGroup: data.logGroup.logGroupName,
      WorkerVpcId: network.vpcId,
      WorkerSecurityGroupId: network.securityGroupId,
      FargateQueueArn: compute.fargateQueue.ref,
      GpuSpotQueueArn: compute.gpuSpotQueue.ref,
      GpuOnDemandQueueArn: compute.gpuOnDemandQueue.ref,
      UtilityDefinitionArn: definitions.utility.ref,
      CpuDefinitionArn: definitions.cpu.ref,
      GpuDefinitionArn: definitions.gpu.ref,
      CpuImageUri: config.cpuImage,
      GpuImageUri: config.gpuImage,
    };
    for (const [name, value] of Object.entries(outputs)) {
      new CfnOutput(this, `${name}Output`, { value }).overrideLogicalId(name);
    }
  }
}
