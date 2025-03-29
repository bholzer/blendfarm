require "aws-sdk-core"

# Configure AWS SDK with just the region, letting the credential provider chain handle authentication
Aws.config.update(region: ENV.fetch("AWS_REGION", "us-east-2"))

# Optionally set profile if specified (only needed for choosing between multiple profiles)
if ENV["AWS_PROFILE"].present?
  Aws.config.update(profile: ENV["AWS_PROFILE"])
end
