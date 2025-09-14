module JobDefinitionsHelper
  def job_definition_action_buttons(job_definition)
    actions = []
    if job_definition.infrastructure_provisioned?
      actions << { text: "Deprovision", path: batch_job_definition_provisioning_path(job_definition), method: :delete }
      actions << { text: "Update", path: batch_job_definition_provisioning_path(job_definition), method: :put }
    end

    if job_definition.infrastructure_unprovisioned?
      actions << { text: "Provision", path: batch_job_definition_provisioning_path(job_definition), method: :post }
    end

    actions
  end
end
