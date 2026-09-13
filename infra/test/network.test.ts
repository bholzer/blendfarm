import assert from 'node:assert/strict';
import { test } from 'node:test';
import { App } from 'aws-cdk-lib';
import { Match, Template } from 'aws-cdk-lib/assertions';
import { NetworkSmokeStack } from '../src/smoke-stack.js';

function template(): Template {
  return Template.fromStack(new NetworkSmokeStack(new App(), 'TestSmoke'));
}

void test('the worker network has no fixed compute or paid-network floor', () => {
  const result = template();
  for (const type of [
    'AWS::EC2::NatGateway',
    'AWS::EC2::EIP',
    'AWS::ElasticLoadBalancingV2::LoadBalancer',
    'AWS::EC2::Instance',
    'AWS::EFS::FileSystem',
    'AWS::RDS::DBInstance',
    'AWS::Lambda::Function',
  ])
    result.resourceCountIs(type, 0);
  result.resourceCountIs('AWS::EC2::VPC', 1);
  result.resourceCountIs('AWS::EC2::InternetGateway', 1);
  result.resourceCountIs('AWS::EC2::Subnet', 2);
  result.resourcePropertiesCountIs('AWS::EC2::Subnet', { MapPublicIpOnLaunch: true }, 2);
  result.resourcePropertiesCountIs(
    'AWS::EC2::VPCEndpoint',
    {
      VpcEndpointType: 'Gateway',
      RouteTableIds: [{ Ref: 'PublicRoutes0' }, { Ref: 'PublicRoutes1' }],
    },
    2,
  );
  result.resourceCountIs('AWS::EC2::VPCEndpoint', 2);
  result.hasResourceProperties('AWS::EC2::SecurityGroup', {
    SecurityGroupIngress: [],
    SecurityGroupEgress: [{ IpProtocol: 'tcp', FromPort: 443, ToPort: 443, CidrIp: '0.0.0.0/0' }],
  });
});

void test('each queue uses one explicit purchase model and GPU capacity drains to zero', () => {
  const result = template();
  result.resourceCountIs('AWS::Batch::ComputeEnvironment', 3);
  result.resourceCountIs('AWS::Batch::JobQueue', 3);
  result.resourcePropertiesCountIs(
    'AWS::Batch::ComputeEnvironment',
    {
      ComputeResources: Match.objectLike({ MinvCpus: 0, DesiredvCpus: 0, MaxvCpus: 16 }),
    },
    2,
  );
  for (const resource of Object.values(result.findResources('AWS::Batch::JobQueue')) as {
    Properties: { ComputeEnvironmentOrder: unknown[] };
  }[]) {
    assert.equal(resource.Properties.ComputeEnvironmentOrder.length, 1);
  }
  result.hasResourceProperties('AWS::EC2::LaunchTemplate', {
    LaunchTemplateData: {
      MetadataOptions: {
        HttpTokens: 'required',
        HttpPutResponseHopLimit: 1,
        HttpEndpoint: 'enabled',
      },
      BlockDeviceMappings: [
        {
          DeviceName: '/dev/xvda',
          Ebs: { VolumeSize: 120, VolumeType: 'gp3', Encrypted: true, DeleteOnTermination: true },
        },
      ],
    },
  });
});

void test('definitions pin digests, expose exact revisions, and bound retries/resources', () => {
  const result = template();
  result.resourceCountIs('AWS::Batch::JobDefinition', 3);
  result.resourcePropertiesCountIs(
    'AWS::Batch::JobDefinition',
    {
      RetryStrategy: { Attempts: 1 },
      Timeout: { AttemptDurationSeconds: 900 },
      ContainerProperties: Match.objectLike({ User: '10001:10001' }),
    },
    3,
  );
  result.resourcePropertiesCountIs(
    'AWS::Batch::JobDefinition',
    {
      PlatformCapabilities: ['FARGATE'],
      ContainerProperties: Match.objectLike({
        EphemeralStorage: { SizeInGiB: 100 },
        NetworkConfiguration: { AssignPublicIp: 'ENABLED' },
        RuntimePlatform: { CpuArchitecture: 'X86_64', OperatingSystemFamily: 'LINUX' },
      }),
    },
    2,
  );
  for (const resource of Object.values(result.findResources('AWS::Batch::JobDefinition')) as {
    Properties: { ContainerProperties: { Image: unknown } };
  }[]) {
    assert.match(JSON.stringify(resource.Properties.ContainerProperties.Image), /@sha256:/);
  }
  for (const name of ['CpuImageDigest', 'GpuImageDigest', 'GpuAmiId'])
    result.hasParameter(name, { Default: Match.absent() });
});

void test('data is private, versioned, retained, metered, and never endpoint-only', () => {
  const result = template();
  result.hasResourceProperties('AWS::S3::Bucket', {
    VersioningConfiguration: { Status: 'Enabled' },
    PublicAccessBlockConfiguration: {
      BlockPublicAcls: true,
      BlockPublicPolicy: true,
      IgnorePublicAcls: true,
      RestrictPublicBuckets: true,
    },
  });
  result.hasResourceProperties('AWS::DynamoDB::Table', { BillingMode: 'PAY_PER_REQUEST' });
  result.hasResourceProperties('AWS::Logs::LogGroup', { RetentionInDays: 14 });
  assert.doesNotMatch(JSON.stringify(result.findResources('AWS::S3::BucketPolicy')), /SourceVpce/);
  assert.match(
    JSON.stringify(result.findResources('AWS::EC2::VPCEndpoint')),
    /starport-layer-bucket/,
  );
});

void test('worker permissions exclude canonical writes, deletes, infrastructure, and submissions', () => {
  const result = template();
  const policies = result.findResources('AWS::IAM::Policy');
  const workerEntry = Object.entries(policies).find(([key]) => key.startsWith('WorkerJobRole'));
  assert.ok(workerEntry);
  const policy = JSON.stringify(workerEntry[1]);
  assert.match(policy, /dynamodb:LeadingKeys/);
  assert.match(policy, /dynamodb:UpdateItem/);
  assert.match(policy, /attempts/);
  assert.doesNotMatch(
    policy,
    /DeleteObject|PutItem|BatchWrite|SubmitJob|PassRole|Administrator|FullAccess/,
  );
  assert.doesNotMatch(policy, /"Resource":"\*"/);
});
