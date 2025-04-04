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
end
