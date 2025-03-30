class Ec2Compute < ApplicationRecord
  include ComputeType

  validates :allocation_strategy, presence: true
  validates :minv_cpus, presence: true
  validates :minv_cpus, numericality: {
    greater_than_or_equal_to: 0,
    less_than_or_equal_to: :maxv_cpus
  }
  validates :instance_types, presence: true
  serialize :instance_types, coder: JSON

  enum :allocation_strategy, {
    best_fit: "BEST_FIT",
    best_fit_progressive: "BEST_FIT_PROGRESSIVE",
    spot_capacity_optimized: "SPOT_CAPACITY_OPTIMIZED",
    spot_price_capacity_optimized: "SPOT_PRICE_CAPACITY_OPTIMIZED"
  }

  def api_type
    "EC2"
  end
end
