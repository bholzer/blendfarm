class AddOrderToComputeEnvironmentJobQueues < ActiveRecord::Migration[8.0]
  def change
    add_column :compute_environment_job_queues, :order, :integer, default: 1
  end
end
