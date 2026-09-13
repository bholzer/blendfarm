# AWS adapter boundary

M02 introduces narrowly scoped AWS SDK v3 adapters for Batch, DynamoDB, S3, SQS, and Cognito. This is a reserved package boundary, with no implemented adapters yet.

Adapters own SDK request shapes, pagination, transport error classification, and explicit retry behavior. Domain code owns durable identities and invariants. Ambiguous Batch submission must not receive an automatic transport retry.
