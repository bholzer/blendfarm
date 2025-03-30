module ComputeType
  extend ActiveSupport::Concern

  included do
    has_one :compute_environment, as: :compute, touch: true
    validates :maxv_cpus, presence: true, numericality: { greater_than: 0 }
  end
end
