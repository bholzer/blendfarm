class ComputeEnvironment < ApplicationRecord
  validates :name, presence: true
  validates :state, presence: true

  enum :state, {
    enabled: "ENABLED",
    disabled: "DISABLED"
  }

  delegated_type :compute, types: %w[Ec2Compute FargateCompute], dependent: :destroy
  accepts_nested_attributes_for :compute

  def api_type
    "MANAGED" # All compute environments will be managed
  end

  def provisioner
    @provisioner ||= ComputeEnvironmentProvisioner.new(self)
  end

  def provision
    provisioner.provision
  end

  def provision_update
    provisioner.update
  end

  def deprovision
    provisioner.deprovision
  end
end
