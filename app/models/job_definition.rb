class JobDefinition < ApplicationRecord
  include InfrastructureResourceable
  PLATFORM_CAPABILITIES = [ "EC2", "FARGATE" ].freeze

  validates :name, presence: true
  validates :image, presence: true
  validates :command, presence: true
  validates :required_memory, presence: true
  validates :required_cpus, presence: true
  serialize :environment, coder: JSON
  serialize :command, coder: JSON
end
