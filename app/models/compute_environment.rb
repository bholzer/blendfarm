class ComputeEnvironment < ApplicationRecord
  include InfrastructureResourceable
  include Discard::Model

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

  before_destroy :ensure_no_job_queues

  private

  def ensure_no_job_queues
    return if job_queues.empty?

    errors.add(:base, "Can not delete compute environment with existing job queues")
    throw(:abort)
  end
end
