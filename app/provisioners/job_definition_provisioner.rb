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
        provisioning_status: "provisioned",
        provisioning_status_reason: "Provisioned successfully"
      )
      Rails.logger.info("Successfully provisioned: #{response.job_definition_arn}")
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end
end
