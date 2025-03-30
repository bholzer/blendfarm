# A concern for models that can be provisioned in an external system
module Provisionable
  extend ActiveSupport::Concern

  def provisioner
    provisioner_class = "#{self.class.name}Provisioner".constantize
    @provisioner ||= provisioner_class.new(self)
  end

  # Create a new resource in external system
  def provision
    provisioner.provision
  end

  # Update an existing resource in external system
  def provision_update
    provisioner.update
  end

  # Delete a resource in external system
  def deprovision
    provisioner.deprovision
  end

  # Check if a resource exists in external system
  def provision_exists?
    provisioner.exists?
  end

  # Sync the local resource from the external system
  def provision_sync
    provisioner.sync
  end
end
