class ComputeEnvironment < ApplicationRecord
  include Provisionable

  validates :name, presence: true
  validates :state, presence: true

  enum :state, {
    enabled: "ENABLED",
    disabled: "DISABLED"
  }

  delegated_type :platform, types: %w[Ec2Platform FargatePlatform], dependent: :destroy
  accepts_nested_attributes_for :platform
end
