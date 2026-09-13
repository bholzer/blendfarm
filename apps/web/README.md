# Web client boundary

The static React client starts in M03, after the M01 worker and network gate is proven. This directory records ownership and dependency boundaries; it does not contain an implemented application.

The client owns sign-in, direct S3 uploads, project and job screens, and results. It consumes `@blendfarm/contracts` and the control API. It must not import AWS credentials, provider adapters, or infrastructure code.
