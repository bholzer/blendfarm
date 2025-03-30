class JobDefinition < ApplicationRecord
  include Provisionable
  PLATFORM_CAPABILITIES = [ "EC2", "FARGATE" ].freeze

  validates :name, presence: true
end
