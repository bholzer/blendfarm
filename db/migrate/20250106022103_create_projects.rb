class CreateProjects < ActiveRecord::Migration[8.0]
  def change
    create_table :projects do |t|
      t.string :name, null: false
      t.text :description
      t.belongs_to :user, null: false, foreign_key: true, type: :string

      t.timestamps
    end
  end
end
