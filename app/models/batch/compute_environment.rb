module Batch
  class ComputeEnvironment < ApplicationRecord
    include InfrastructureResourceable
    include Discard::Model

    validates :name, presence: true
    validates :state, presence: true

    enum :state, {
      enabled: "ENABLED",
      disabled: "DISABLED"
    }

    enum :compute_type, [ :ec2, :ec2_spot, :fargate, :fargate_spot ]
    delegated_type :platform, types: %w[Batch::Ec2Platform Batch::FargatePlatform], dependent: :destroy
    accepts_nested_attributes_for :platform

    has_many :compute_environment_job_queues, dependent: :destroy
    has_many :job_queues, through: :compute_environment_job_queues

    after_initialize :set_platform_type_from_compute_type
    before_validation :set_platform_type_from_compute_type

    def self.platform_type_from_compute_type(compute_type)
      case compute_type.to_sym
      when :ec2, :ec2_spot
        Ec2Platform
      when :fargate, :fargate_spot
        FargatePlatform
      end
    end

    private

    def set_platform_type_from_compute_type
      return unless compute_type.present?

      platform_type = self.class.platform_type_from_compute_type(compute_type)
      return if platform_type.nil?

      if platform.nil? || !platform.is_a?(platform_type)
        self.platform = platform_type.new
      end
    end

    def ensure_no_job_queues
      return if job_queues.empty?

      errors.add(:base, "Can not delete compute environment with existing job queues")
      throw(:abort)
    end
  end
end
