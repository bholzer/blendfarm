class AddTypeEnumToComputeEnvironment < ActiveRecord::Migration[8.0]
  def change
    add_column :compute_environments, :compute_type, :integer, null: false, default: 0
  end
end
