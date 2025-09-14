module JobQueuesHelper
  def job_queue_action_buttons(job_queue)
    actions = []
    if job_queue.infrastructure_provisioned?
      actions << { text: "Deprovision", path: batch_job_queue_provisioning_path(job_queue), method: :delete }
      actions << { text: "Update", path: batch_job_queue_provisioning_path(job_queue), method: :put }
    end

    if job_queue.infrastructure_unprovisioned?
      actions << { text: "Provision", path: batch_job_queue_provisioning_path(job_queue), method: :post }
    end

    actions
  end
end
