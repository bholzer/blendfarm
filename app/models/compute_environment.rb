class ComputeEnvironment < ApplicationRecord
  include Provisionable

  validates :name, presence: true
  validates :state, presence: true

  enum :state, {
    enabled: "ENABLED",
    disabled: "DISABLED"
  }

  delegated_type :compute, types: %w[Ec2Compute FargateCompute], dependent: :destroy
  accepts_nested_attributes_for :compute
end
