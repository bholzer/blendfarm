class Project < ApplicationRecord
  include Discard::Model
  belongs_to :user
  has_many_attached :blend_files
  validates_presence_of :name
end
