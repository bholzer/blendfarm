class ComputeEnvironment < ApplicationRecord
  validates :name, presence: true
  validates :compute_type, presence: true
  validates :compute_type, inclusion: { in: self.class.compute_types.values }
  validates :state, presence: true
  validates :state, inclusion: { in: self.class.states.values }
  validates :maxv_cpus, presence: true, numericality: { greater_than: 0 }

  # delegated_type :compute_type, types: compute_types.keys

  # EC2-specific fields
  with_options if: :ec2? do
    validates :allocation_strategy, presence: true
    validates :instance_types, presence: true
    validates :minv_cpus, presence: true
    validates :minv_cpus, numericality: { greater_than_or_equal_to: 0 }
    validates :minv_cpus, numericality: { less_than_or_equal_to: :maxv_cpus }
    validates :allocation_strategy, inclusion: { in: self.class.allocation_strategies.values }
  end

  serialize :instance_types, coder: JSON

  enum :compute_type, {
    ec2: "EC2",
    spot: "SPOT",
    fargate: "FARGATE",
    fargate_spot: "FARGATE_SPOT"
  }

  enum :allocation_strategy, {
    best_fit: "BEST_FIT",
    best_fit_progressive: "BEST_FIT_PROGRESSIVE",
    spot_capacity_optimized: "SPOT_CAPACITY_OPTIMIZED",
    spot_price_capacity_optimized: "SPOT_PRICE_CAPACITY_OPTIMIZED"
  }

  enum :state, {
    enabled: "ENABLED",
    disabled: "DISABLED"
  }
end
