class InfrastructureResourceLifecycleJob < ApplicationJob
  queue_as :default

  VALID_ACTIONS = %i[create update delete sync].freeze

  def perform(model, action)
    action_sym = action.to_sym
    unless VALID_ACTIONS.include?(action_sym)
      Rails.logger.error("Invalid action '#{action}' requested for #{model.class.name} ID #{model.id}")
      return
    end

    begin
      model.infrastructure_resource.public_send(action_sym)
      Rails.logger.info("#{action_sym} job completed successfully for #{model.class.name} ID #{model.id}")
    rescue => e
      # This rescue is a fallback for unexpected errors *outside* the Resource's handling.
      Rails.logger.error("Error performing #{action_sym} for #{model.class.name} ID #{model.id}: #{e.message}")
      Rails.logger.error(e.backtrace.join("\n"))
      model.update_columns(infrastructure_status: :error, infrastructure_status_message: "Job failed: #{e.message}")
    end
  end
end
