class Project < ApplicationRecord
  belongs_to :user
  has_many_attached :assets
  validates_presence_of :name
end
