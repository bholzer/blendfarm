class User < ApplicationRecord
  devise :database_authenticatable, :registerable,
         :recoverable, :rememberable, :validatable,
         :trackable, :lockable

  validates :email, presence: true, uniqueness: true

  has_many :projects, dependent: :destroy
end
