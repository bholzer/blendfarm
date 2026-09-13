import { aws_ec2 as ec2, Fn } from 'aws-cdk-lib';
import type { Construct } from 'constructs';
import type { SmokeData } from './data.js';

interface PublicSubnet {
  readonly subnet: ec2.CfnSubnet;
  readonly routeTable: ec2.CfnRouteTable;
  readonly route: ec2.CfnRoute;
}

export interface SmokeNetwork {
  readonly vpcId: string;
  readonly subnetIds: string[];
  readonly securityGroupId: string;
  readonly attachment: ec2.CfnVPCGatewayAttachment;
}

function publicSubnet(
  scope: Construct,
  vpc: ec2.CfnVPC,
  gateway: ec2.CfnInternetGateway,
  index: number,
): PublicSubnet {
  const subnet = new ec2.CfnSubnet(scope, `PublicSubnet${String(index)}`, {
    vpcId: vpc.ref,
    cidrBlock: `10.64.${String(index)}.0/24`,
    availabilityZone: Fn.select(index, Fn.getAzs()),
    mapPublicIpOnLaunch: true,
  });
  const routeTable = new ec2.CfnRouteTable(scope, `PublicRoutes${String(index)}`, {
    vpcId: vpc.ref,
  });
  new ec2.CfnSubnetRouteTableAssociation(scope, `PublicAssociation${String(index)}`, {
    subnetId: subnet.ref,
    routeTableId: routeTable.ref,
  });
  const route = new ec2.CfnRoute(scope, `InternetRoute${String(index)}`, {
    routeTableId: routeTable.ref,
    destinationCidrBlock: '0.0.0.0/0',
    gatewayId: gateway.ref,
  });
  return { subnet, routeTable, route };
}

function gatewayEndpoints(
  scope: Construct,
  vpcId: string,
  routes: string[],
  data: SmokeData,
): void {
  new ec2.CfnVPCEndpoint(scope, 'S3Gateway', {
    vpcId,
    routeTableIds: routes,
    vpcEndpointType: 'Gateway',
    serviceName: Fn.sub('com.amazonaws.${AWS::Region}.s3'),
    policyDocument: {
      Version: '2012-10-17',
      Statement: [
        {
          Effect: 'Allow',
          Principal: '*',
          Action: [
            's3:GetObject',
            's3:GetObjectVersion',
            's3:PutObject',
            's3:AbortMultipartUpload',
          ],
          Resource: data.bucket.arnForObjects('*'),
        },
        {
          Effect: 'Allow',
          Principal: '*',
          Action: 's3:GetObject',
          Resource: Fn.sub(
            'arn:${AWS::Partition}:s3:::prod-${AWS::Region}-starport-layer-bucket/*',
          ),
        },
      ],
    },
  });
  new ec2.CfnVPCEndpoint(scope, 'DynamoGateway', {
    vpcId,
    routeTableIds: routes,
    vpcEndpointType: 'Gateway',
    serviceName: Fn.sub('com.amazonaws.${AWS::Region}.dynamodb'),
    policyDocument: {
      Version: '2012-10-17',
      Statement: [
        {
          Effect: 'Allow',
          Principal: '*',
          Action: ['dynamodb:GetItem', 'dynamodb:UpdateItem'],
          Resource: data.coordination.tableArn,
        },
      ],
    },
  });
}

export function workerNetwork(scope: Construct, data: SmokeData): SmokeNetwork {
  const vpc = new ec2.CfnVPC(scope, 'WorkerVpc', {
    cidrBlock: '10.64.0.0/16',
    enableDnsHostnames: true,
    enableDnsSupport: true,
  });
  const gateway = new ec2.CfnInternetGateway(scope, 'InternetGateway');
  const attachment = new ec2.CfnVPCGatewayAttachment(scope, 'GatewayAttachment', {
    vpcId: vpc.ref,
    internetGatewayId: gateway.ref,
  });
  const publicSubnets = [0, 1].map((index) => publicSubnet(scope, vpc, gateway, index));
  for (const { route } of publicSubnets) route.addResourceDependency(attachment);
  const securityGroup = new ec2.CfnSecurityGroup(scope, 'WorkerSecurityGroup', {
    vpcId: vpc.ref,
    groupDescription: 'No inbound traffic; TLS egress for AWS services.',
    securityGroupIngress: [],
    securityGroupEgress: [{ ipProtocol: 'tcp', fromPort: 443, toPort: 443, cidrIp: '0.0.0.0/0' }],
  });
  gatewayEndpoints(
    scope,
    vpc.ref,
    publicSubnets.map(({ routeTable }) => routeTable.ref),
    data,
  );
  return {
    vpcId: vpc.ref,
    subnetIds: publicSubnets.map(({ subnet }) => subnet.ref),
    securityGroupId: securityGroup.attrGroupId,
    attachment,
  };
}
