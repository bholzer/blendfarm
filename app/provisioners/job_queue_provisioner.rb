class JobQueueProvisioner
  def initialize(job_queue)
    @job_queue = job_queue
    @client = Aws::Batch::Client.new
  end

  def provision
    response = @client.create_job_queue(Aws::JobQueueSerializer.new(@job_queue).create_params)

    if response.successful?
      @job_queue.update!(
        arn: response.job_queue_arn,
        status: "provisioned",
        status_reason: "Provisioned successfully"
      )
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end

  def update
    response = @client.update_job_queue(Aws::JobQueueSerializer.new(@job_queue).update_params)

    if response.successful?
      @job_queue.update!(status: "provisioned", status_reason: "Provisioned successfully")
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end

  def deprovision
    return unless @job_queue.arn.present?

    response = @client.delete_job_queue(job_queue: @job_queue.arn)

    if response.successful?
      @job_queue.update!(status: "deprovisioned", status_reason: "Deprovisioned successfully")
      response
    else
      handle_error("AWS returned unsuccessful response")
    end
  end

  def exists?
    @client.describe_job_queues(job_queues: [ @job_queue.name ]).job_queues.any?
  rescue Aws::Batch::Errors::ResourceNotFoundException
    false
  end

  def sync
    return unless @job_queue.arn.present?

    response = @client.describe_job_queues(job_queues: [ @job_queue.name ])

    if response.job_queues.any?
      jq = response.job_queues.first
      @job_queue.update!(
        priority: jq.priority,
        state: jq.state,
        status: jq.status,
        status_reason: jq.status_reason
      )
    end
  end

  private

  def handle_error(message, exception = nil)
    Rails.logger.error(message)
    Rails.logger.error(exception.backtrace.join("\n")) if exception
    @job_queue.update(status: "error", status_reason: message)
    raise ProvisioningError, message
  end
end
