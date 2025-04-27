class CreateJobQueues < ActiveRecord::Migration[8.0]
  def change
    create_table :job_queues do |t|
      t.string :name, null: false
      t.integer :priority, null: false, default: 1
      t.string :state, null: false, default: "ENABLED"
      t.string :arn
      t.integer :infrastructure_status, null: false, default: 0
      t.text :infrastructure_status_message

      t.timestamps
    end

    create_table :compute_environment_job_queues do |t|
      t.references :compute_environment, null: false, foreign_key: true
      t.references :job_queue, null: false, foreign_key: true
      t.integer :order, null: false, default: 1

      t.timestamps
    end

    add_index :compute_environment_job_queues, [ :compute_environment_id, :job_queue_id ], unique: true, name: 'index_compute_env_job_queues'
  end
end
