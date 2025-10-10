class Project < ApplicationRecord
  include Discard::Model
  belongs_to :user
  has_many :assets, dependent: :destroy
  validates_presence_of :name
end
