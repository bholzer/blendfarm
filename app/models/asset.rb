class Asset < ApplicationRecord
  belongs_to :project, optional: true
  belongs_to :job, optional: true
  has_one_attached :file

  validates :file, presence: true

  def filename
    file.filename.to_s if file.attached?
  end

  def file_size
    file.blob.byte_size if file.attached?
  end
end
