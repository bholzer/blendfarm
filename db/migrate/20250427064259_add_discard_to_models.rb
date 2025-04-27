class AddDiscardToModels < ActiveRecord::Migration[8.0]
  def change
    add_column :compute_environments, :discarded_at, :datetime
    add_column :job_definitions, :discarded_at, :datetime
    add_column :job_queues, :discarded_at, :datetime
    add_column :projects, :discarded_at, :datetime
    add_column :users, :discarded_at, :datetime

    add_index :compute_environments, :discarded_at
    add_index :job_definitions, :discarded_at
    add_index :job_queues, :discarded_at
    add_index :projects, :discarded_at
    add_index :users, :discarded_at
  end
end
