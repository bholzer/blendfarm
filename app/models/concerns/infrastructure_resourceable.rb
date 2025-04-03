module InfrastructureResourceable
  extend ActiveSupport::Concern
  def infrastructure_resource
    @infrastructure_resource ||= "Infrastructure::#{self.class.name}::Resource".constantize.new(self)
  end
  delegate :create, :update, :delete, :fetch, :exists?, :sync, to: :infrastructure_resource, prefix: :infra
end
