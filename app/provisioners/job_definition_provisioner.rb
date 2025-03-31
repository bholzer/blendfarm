class JobDefinitionProvisioner
  def initialize(job_definition)
    @job_definition = job_definition
    @client = Aws::Batch::Client.new
  end

  def provision
    Rails.logger.info("Provisioning AWS Batch Job Definition: #{@job_definition.name}")

    response = @client.register_job_definition(
      Aws::JobDefinitionSerializer.new(@job_definition).register_params
    )

    if response.successful?
      @job_definition.update!(
        arn: response.job_definition_arn,
        revision: response.revision,
        status: "provisioned",
        status_reason: "Provisioned successfully"
      )
      Rails.logger.info("Successfully provisioned: #{response.job_definition_arn}")
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end

  def update
    Rails.logger.info("Updating AWS Batch Job Definition: #{@job_definition.name}")
    response = provision
    Rails.logger.info("Successfully updated job definition")
    response
  rescue => e
    handle_error("Error updating job definition: #{e.message}", e)
  end

  def deprovision
    Rails.logger.info("Deprovisioning AWS Batch Job Definition: #{@job_definition.name}")

    response = @client.deregister_job_definition(job_definition: @job_definition.arn)

    if response.successful?
      @job_definition.update!(
        arn: nil,
        revision: nil,
        status: "deprovisioned"
      )
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end

  def exists?
    @client.describe_job_definitions(
      job_definitions: [ @job_definition.arn ]
    ).job_definitions.any?
  rescue Aws::Batch::Errors::ClientException => e
    if e.message.include?("not found")
      false
    else
      raise e
    end
  end

  def sync
    return unless @job_definition.arn.present?

    response = @client.describe_job_definitions(job_definitions: [ @job_definition.arn ])

    Rails.logger.info("Syncing job definition: #{@job_definition.name}")
    Rails.logger.info("Response: #{response.job_definitions.first.inspect}")
    if response.job_definitions.any?
      job_definition = response.job_definitions.first
      @job_definition.update!(
        image: job_definition.ecs_properties.task_properties.first.containers.first.image,
        command: job_definition.ecs_properties.task_properties.first.containers.first.command,
        environment: job_definition.ecs_properties.task_properties.first.containers.first.environment.map { |e| [ e.name, e.value ] }.to_h,
        required_memory: job_definition.ecs_properties.task_properties.first.containers.first.resource_requirements.find { |r| r.type == "MEMORY" }&.value,
        required_cpus: job_definition.ecs_properties.task_properties.first.containers.first.resource_requirements.find { |r| r.type == "VCPU" }&.value,
        required_gpus: job_definition.ecs_properties.task_properties.first.containers.first.resource_requirements.find { |r| r.type == "GPU" }&.value,
        revision: job_definition.revision,
      )
    end
  end

  private

  def handle_error(message, exception = nil)
    Rails.logger.error(message)
    Rails.logger.error(exception.backtrace.join("\n")) if exception
    @job_definition.update(status: "error", status_reason: message)
    raise ProvisioningError, message
  end
end
