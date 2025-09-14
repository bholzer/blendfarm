module ComputeEnvironmentsHelper
  def compute_environment_table_headers
    [ "Name", "Platform", "State", "Allocation Strategy", "Min vCPUs", "Max vCPUs", "Created At", "Actions" ]
  end

  def compute_environment_platform_name(compute_environment)
    compute_environment.platform_type.underscore.titleize.split(" ").first
  end

  def compute_environment_state_color(compute_environment)
    case compute_environment.state
    when "enabled"
      :green
    when "disabled"
      :red
    else
      :gray
    end
  end

  def compute_environment_action_buttons(compute_environment)
    actions = []
    if compute_environment.infrastructure_provisioned?
      actions << { text: "Deprovision", path: batch_compute_environment_provisioning_path(compute_environment), method: :delete }
      actions << { text: "Update", path: batch_compute_environment_provisioning_path(compute_environment), method: :put }
    end

    if compute_environment.infrastructure_unprovisioned?
      actions << { text: "Provision", path: batch_compute_environment_provisioning_path(compute_environment), method: :post }
    end

    actions
  end
end
