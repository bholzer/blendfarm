class CreateAssets < ActiveRecord::Migration[8.0]
  def change
    create_table :assets do |t|
      t.references :project, foreign_key: true
      t.references :job, foreign_key: true

      t.timestamps
    end
  end
end
