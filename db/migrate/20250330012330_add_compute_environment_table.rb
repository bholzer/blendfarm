class AddComputeEnvironmentTable < ActiveRecord::Migration[8.0]
  def change
    create_table :compute_environments do |t|
      t.string :name, null: false
      t.string :state, null: false, default: "ENABLED"
      t.string :arn
      t.integer :infrastructure_status, null: false, default: 0
      t.text :infrastructure_status_message
      t.references :platform, polymorphic: true, null: false, index: true
      t.timestamps

      # Add indexes for commonly queried fields
      t.index :name
      t.index :state
      t.index :infrastructure_status
    end

    create_table :ec2_platforms do |t|
      t.string :allocation_strategy, null: false, default: "BEST_FIT"
      t.integer :minv_cpus, null: false, default: 0
      t.integer :maxv_cpus, null: false, default: 4
      t.text :instance_types, null: false, default: '[]'
      t.timestamps
    end

    create_table :fargate_platforms do |t|
      t.integer :maxv_cpus, null: false, default: 4
      t.timestamps
    end
  end
end
