class CreateJobDefinition < ActiveRecord::Migration[8.0]
  def change
    create_table :job_definitions do |t|
      t.string :name, null: false
      t.string :image, null: false, default: "ubuntu:latest"
      t.string :command, null: false
      t.string :environment, null: false, default: '{}'
      t.integer :required_memory, null: false, default: 1024
      t.integer :required_cpus, null: false, default: 1
      t.integer :required_gpus
      t.string :arn
      t.integer :revision
      t.string :status
      t.string :status_reason

      t.timestamps
    end
  end
end
