class ComputeEnvironmentProvisioner
  class ProvisioningError < StandardError; end

  def initialize(compute_environment_model)
    @model = compute_environment_model
    @client = Aws::Batch::Client.new
  end

  def provision
    Rails.logger.info("Provisioning AWS Batch Compute Environment: #{@model.name}")

    response = @client.create_compute_environment(
      Aws::ComputeEnvironmentSerializer.new(@model).create_params
    )

    if response.successful?
      @model.update!(
        arn: response.compute_environment_arn,
        provisioning_status: "provisioned",
        provisioning_status_reason: "Provisioned successfully"
      )
      Rails.logger.info("Successfully provisioned: #{response.compute_environment_arn}")
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  rescue Aws::Batch::Errors::ServiceError => e
    handle_error("AWS Batch error: #{e.message}", e)
  rescue => e
    handle_error("Unexpected error: #{e.message}", e)
  end

  def update
    return unless @model.arn.present?

    Rails.logger.info("Updating AWS Batch Compute Environment: #{@model.arn}")

    response = @client.update_compute_environment(
      Aws::ComputeEnvironmentSerializer.new(@model).update_params
    )

    if response.successful?
      Rails.logger.info("Successfully updated compute environment")
      response
    else
      handle_error("AWS returned unsuccessful response for update")
    end
  rescue => e
    handle_error("Error updating compute environment: #{e.message}", e)
  end

  def deprovision
    return unless @model.arn.present?

    Rails.logger.info("Deprovisioning AWS Batch Compute Environment: #{@model.arn}")

    new_state = "disabled"

    # First disable the environment
    @client.update_compute_environment(
      compute_environment: @model.arn,
      state: ComputeEnvironment.states[new_state]
    )

    # Wait for the environment to be fully disabled before deletion
    wait_for_compute_environment_status("VALID")

    # Then delete it
    response = @client.delete_compute_environment(compute_environment: @model.arn)

    if response.successful?
      @model.update!(
        arn: nil,
        state: new_state,
        provisioning_status: "deprovisioned",
        provisioning_status_reason: "Deprovisioned successfully"
      )
      Rails.logger.info("Successfully deprovisioned compute environment")
      response
    else
      handle_error("AWS returned unsuccessful response for deletion")
    end
  rescue => e
    handle_error("Error deprovisioning compute environment: #{e.message}", e)
  end

  def exists?
    return false unless @model.arn.present?

    @client.describe_compute_environments(
      compute_environments: [ @model.arn ]
    ).compute_environments.any?
  rescue Aws::Batch::Errors::ClientException => e
    if e.message.include?("not found")
      false
    else
      raise e
    end
  end

  # Helper for syncing model with actual AWS state
  def sync
    return unless @model.arn.present?

    response = @client.describe_compute_environments(
      compute_environments: [ @model.arn ]
    )

    if response.compute_environments.any?
      env = response.compute_environments.first
      @model.update!(
        state: ComputeEnvironment.states.key(env.state),
        provisioning_status: env.status.downcase,
        provisioning_status_reason: env.status_reason
      )
    else
      @model.update!(
        provisioning_status: "sync_error",
        provisioning_status_reason: "AWS Batch Compute Environment not found",
        arn: nil
      )
    end
  rescue => e
    Rails.logger.error("Error syncing with AWS: #{e.message}")
    raise e
  end

  private

  def handle_error(message, exception = nil)
    Rails.logger.error(message)
    Rails.logger.error(exception.backtrace.join("\n")) if exception

    @model.update(
      provisioning_status: "error",
      provisioning_status_reason: message
    )

    raise ProvisioningError, message
  end

  def wait_for_compute_environment_status(target_status, max_attempts = 30, delay = 3)
    Rails.logger.info("Waiting for compute environment to reach status: #{target_status}")

    attempts = 0
    loop do
      response = @client.describe_compute_environments(compute_environments: [ @model.arn ])

      if response.compute_environments.empty?
        raise "Compute environment not found: #{@model.arn}"
      end

      env = response.compute_environments.first
      current_status = env.status

      Rails.logger.info("Current compute environment status: #{current_status}")

      break if current_status == target_status

      attempts += 1
      if attempts >= max_attempts
        raise "Timed out waiting for compute environment to reach status: #{target_status}"
      end

      sleep(delay)
    end

    Rails.logger.info("Compute environment reached status: #{target_status}")
  end
end
