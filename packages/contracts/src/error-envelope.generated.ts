/* Generated from canonical JSON Schema. Run npm run generate -w @blendfarm/contracts. */

export type Identifier = string;

export interface ErrorEnvelope {
  error: {
    code: string;
    message: string;
    retryable: boolean;
    requestId: Identifier;
    details?: {
      field?: string;
      reason?: string;
      providerReason?: string;
    };
  };
}
