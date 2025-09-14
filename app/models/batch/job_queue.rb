module Batch
  class JobQueue < ApplicationRecord
    include InfrastructureResourceable
    include Discard::Model

    validates :name, presence: true
    validates :priority, presence: true, numericality: { greater_than_or_equal_to: 0 }
    validates :state, presence: true

    enum :state, {
      enabled: "ENABLED",
      disabled: "DISABLED"
    }

    has_many :compute_environment_job_queues, dependent: :destroy
    has_many :compute_environments, through: :compute_environment_job_queues
    validates :compute_environments, presence: true
  end
end
