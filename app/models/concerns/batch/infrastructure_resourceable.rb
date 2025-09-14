module Batch
  module InfrastructureResourceable
    extend ActiveSupport::Concern

    included do
      enum :infrastructure_status, [
        :unprovisioned,
        :provisioning,
        :provisioned,
        :deprovisioning,
        :updating,
        :error
      ], prefix: :infrastructure, default: :unprovisioned

      validates :infrastructure_status, presence: true
    end

    def infrastructure_resource
      @infrastructure_resource ||= "Infrastructure::#{self.class.name}::Resource".constantize.new(self)
    end
    delegate :create, :update, :delete, :fetch, :exists?, :sync, to: :infrastructure_resource, prefix: :infrastructure

    # TODO: these may belong in the BaseResource instead
    def infrastructure_create_later
      enqueue_lifecycle_job(:create)
    end

    def infrastructure_update_later
      enqueue_lifecycle_job(:update)
    end

    def infrastructure_delete_later
      enqueue_lifecycle_job(:delete)
    end

    def infrastructure_sync_later
      enqueue_lifecycle_job(:sync)
    end

    private

    def enqueue_lifecycle_job(action)
      target_status = pre_action_status_for(action)

      if target_status
        begin
          update_columns(infrastructure_status: target_status, infrastructure_status_message: "#{target_status.to_s.capitalize} queued")
          Rails.logger.info("Set status to '#{target_status}' for #{self.class.name} ID #{self.id} before enqueuing #{action} job.")
        rescue => e
          Rails.logger.error("Failed to set pre-job status '#{target_status}' for #{self.class.name} ID #{self.id}: #{e.message}")
        end
      end

      Rails.logger.info("Enqueueing #{action} job for #{self.class.name} ID #{self.id}")
      InfrastructureResourceLifecycleJob.perform_later(self, action)
      true
    end

    def pre_action_status_for(action)
      case action.to_sym
      when :create then :provisioning
      when :update then :updating
      when :delete then :deprovisioning
      else
        Rails.logger.warn("Cannot determine pre-job status for action '#{action}' on #{self.class.name} ID #{self.id}")
        nil
      end
    end
  end
end
