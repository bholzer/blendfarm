module Batch
  module ComputePlatform
    extend ActiveSupport::Concern

    included do
      has_one :compute_environment, as: :platform, touch: true
      validates :maxv_cpus, presence: true, numericality: { greater_than: 0 }
    end
  end
end
