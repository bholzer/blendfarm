class ComputeEnvironment < ApplicationRecord
  include InfrastructureResourceable
  validates :name, presence: true
  validates :state, presence: true

  enum :state, {
    enabled: "ENABLED",
    disabled: "DISABLED"
  }

  delegated_type :platform, types: %w[Ec2Platform FargatePlatform], dependent: :destroy
  accepts_nested_attributes_for :platform

  has_many :compute_environment_job_queues, dependent: :destroy
  has_many :job_queues, through: :compute_environment_job_queues
end
