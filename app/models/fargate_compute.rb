class FargateCompute < ApplicationRecord
  include ComputeType

  def api_type
    "FARGATE"
  end
end
