import { aws_iam as iam, Stack } from 'aws-cdk-lib';
import type { Construct } from 'constructs';
import type { SmokeData } from './data.js';
import type { SmokeParameters } from './parameters.js';

function imageAndLogPolicies(role: iam.Role, data: SmokeData, repositories: string[]): void {
  // GetAuthorizationToken has no resource-level permission support. It grants no repository read by itself.
  role.addToPolicy(
    new iam.PolicyStatement({ actions: ['ecr:GetAuthorizationToken'], resources: ['*'] }),
  );
  role.addToPolicy(
    new iam.PolicyStatement({
      actions: [
        'ecr:BatchCheckLayerAvailability',
        'ecr:GetDownloadUrlForLayer',
        'ecr:BatchGetImage',
      ],
      resources: repositories,
    }),
  );
  role.addToPolicy(
    new iam.PolicyStatement({
      actions: ['logs:CreateLogStream', 'logs:PutLogEvents'],
      resources: [`${data.logGroup.logGroupArn}:*`],
    }),
  );
}

function workerRole(scope: Construct, data: SmokeData, config: SmokeParameters): iam.Role {
  const role = new iam.Role(scope, 'WorkerJobRole', {
    assumedBy: new iam.ServicePrincipal('ecs-tasks.amazonaws.com'),
  });
  const prefix = `installations/${config.installationId}`;
  role.addToPolicy(
    new iam.PolicyStatement({
      actions: ['s3:GetObject', 's3:GetObjectVersion'],
      resources: [
        data.bucket.arnForObjects(`${prefix}/inputs/*`),
        data.bucket.arnForObjects(`${prefix}/control/*`),
      ],
    }),
  );
  role.addToPolicy(
    new iam.PolicyStatement({
      actions: ['s3:PutObject', 's3:AbortMultipartUpload'],
      resources: [data.bucket.arnForObjects(`${prefix}/attempts/*`)],
    }),
  );
  role.addToPolicy(
    new iam.PolicyStatement({
      actions: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
      resources: [data.coordination.tableArn],
      conditions: {
        'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [`I#${config.installationId}#RUN#*`] },
      },
    }),
  );
  return role;
}

export interface SmokeRoles {
  readonly execution: iam.Role;
  readonly worker: iam.Role;
  readonly instanceProfile: iam.CfnInstanceProfile;
}

export function executionRoles(
  scope: Construct,
  data: SmokeData,
  config: SmokeParameters,
): SmokeRoles {
  const execution = new iam.Role(scope, 'TaskExecutionRole', {
    assumedBy: new iam.ServicePrincipal('ecs-tasks.amazonaws.com'),
  });
  imageAndLogPolicies(execution, data, config.repositoryArns);
  const instance = new iam.Role(scope, 'Ec2InstanceRole', {
    assumedBy: new iam.ServicePrincipal('ec2.amazonaws.com'),
  });
  imageAndLogPolicies(instance, data, config.repositoryArns);
  // ECS agent registration/discovery and polling APIs do not all support resource constraints.
  instance.addToPolicy(
    new iam.PolicyStatement({
      actions: [
        'ecs:RegisterContainerInstance',
        'ecs:DiscoverPollEndpoint',
        'ecs:Poll',
        'ecs:StartTelemetrySession',
        'ecs:Submit*',
        'ecs:UpdateContainerInstancesState',
        'ecs:DeregisterContainerInstance',
      ],
      resources: ['*'],
      conditions: { StringEquals: { 'aws:RequestedRegion': Stack.of(scope).region } },
    }),
  );
  const instanceProfile = new iam.CfnInstanceProfile(scope, 'Ec2InstanceProfile', {
    roles: [instance.roleName],
  });
  return { execution, worker: workerRole(scope, data, config), instanceProfile };
}
