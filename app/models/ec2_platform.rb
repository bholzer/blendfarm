class Ec2Platform < ApplicationRecord
  include ComputePlatform

  INSTANCE_SIZES = {
    x86: %w[large xlarge 2xlarge 4xlarge 8xlarge 16xlarge],
    arm: %w[medium large xlarge 2xlarge 4xlarge 8xlarge 16xlarge]
  }
  INSTANCE_TYPES = {
    general_purpose_x86: INSTANCE_SIZES[:x86].flat_map { |size| [ "m6i.#{size}", "m7i.#{size}" ] },
    compute_optimized_x86: INSTANCE_SIZES[:x86].flat_map { |size| [ "c6i.#{size}", "c7i.#{size}" ] },
    general_purpose_arm: INSTANCE_SIZES[:arm].flat_map { |size| [ "m6g.#{size}", "m7g.#{size}", "m8g.#{size}" ] },
    compute_optimized_arm: INSTANCE_SIZES[:arm].flat_map { |size| [ "c6g.#{size}", "c7g.#{size}", "c8g.#{size}" ] },
    accelerated_x86: %w[
      p4d.24xlarge
      g4ad.xlarge g4ad.2xlarge g4ad.4xlarge g4ad.8xlarge g4ad.16xlarge
      g4dn.xlarge g4dn.2xlarge g4dn.4xlarge g4dn.8xlarge g4dn.12xlarge g4dn.16xlarge g4dn.metal
      g5.xlarge g5.2xlarge g5.4xlarge g5.8xlarge g5.12xlarge g5.16xlarge g5.24xlarge g5.48xlarge
      g6.xlarge g6.2xlarge g6.4xlarge g6.8xlarge g6.12xlarge g6.16xlarge g6.24xlarge g6.48xlarge g6.96xlarge
    ],
    accelerated_arm: %w[ g5g.xlarge g5g.2xlarge g5g.4xlarge g5g.8xlarge g5g.16xlarge g5g.metal ]
  }

  validates :allocation_strategy, presence: true
  validates :minv_cpus, presence: true
  validates :minv_cpus, numericality: {
    greater_than_or_equal_to: 0,
    less_than_or_equal_to: :maxv_cpus
  }
  validates :instance_types, presence: true
  serialize :instance_types, coder: JSON, type: Array

  enum :allocation_strategy, {
    best_fit: "BEST_FIT",
    best_fit_progressive: "BEST_FIT_PROGRESSIVE",
    spot_capacity_optimized: "SPOT_CAPACITY_OPTIMIZED",
    spot_price_capacity_optimized: "SPOT_PRICE_CAPACITY_OPTIMIZED"
  }
end
