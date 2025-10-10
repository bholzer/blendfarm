class Job < ApplicationRecord
  belongs_to :project
  has_one :blend_file, class_name: "Asset"
end
