import { App } from 'aws-cdk-lib';
import { NetworkSmokeStack } from './smoke-stack.js';

// Synthesis performs no AWS lookups and creates no billable resources.
const app = new App({ outdir: 'cdk.out' });
new NetworkSmokeStack(app, 'BlendfarmNetworkSmoke', {
  description:
    'Blendfarm M01 candidate network smoke stack; no NAT, inbound worker ports, or idle workers.',
});
app.synth();
