class AddProvisioningColumnsToComputeEnvironment < ActiveRecord::Migration[8.0]
  def change
    add_column :compute_environments, :arn, :string
    add_column :compute_environments, :provisioning_status, :string
    add_column :compute_environments, :provisioning_status_reason, :string
  end
end
