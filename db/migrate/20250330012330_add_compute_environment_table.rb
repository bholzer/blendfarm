class AddComputeEnvironmentTable < ActiveRecord::Migration[8.0]
  def change
    create_table :compute_environments do |t|
      t.string :name, null: false
      t.string :compute_type, null: false, default: "EC2"
      t.string :state, null: false, default: "ENABLED"
      t.integer :maxv_cpus, null: false, default: 4
      t.timestamps

      # EC2-specific fields
      t.string :allocation_strategy
      t.integer :minv_cpus
      t.text :instance_types

      # Add indexes for commonly queried fields
      t.index :name
      t.index :compute_type
      t.index :state
    end
  end
end
