module Batch
  class ComputeEnvironmentJobQueue < ApplicationRecord
    belongs_to :compute_environment, inverse_of: :compute_environment_job_queues
    belongs_to :job_queue, inverse_of: :compute_environment_job_queues

    validates :order, presence: true, numericality: { greater_than_or_equal_to: 0 }
  end
end
