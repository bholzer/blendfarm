module Aws
  class ComputeEnvironmentSerializer
    attr_reader :compute_environment, :compute
    def initialize(compute_environment)
      @compute_environment = compute_environment
      @compute = compute_environment.compute
    end

    def create_params
      {
        type: "MANAGED",
        compute_environment_name: compute_environment.name,
        state: compute_environment.state,
        compute_resources: compute_resources_params
      }
    end

    def update_params
      {
        compute_environment: compute_environment.arn,
        state: compute_environment.state,
        compute_resources: compute_resources_params
      }
    end

    private

    def compute_resources_params
      resource_params = case compute
      when Ec2Compute
        ec2_compute_resources_params
      when FargateCompute
        fargate_compute_resources_params
      end

      common_compute_resources_params.merge(resource_params)
    end

    def common_compute_resources_params
      {
        subnets: ENV["AWS_BATCH_SUBNETS"].split(","),
        instance_role: ENV["AWS_BATCH_INSTANCE_ROLE"],
        security_group_ids: ENV["AWS_BATCH_SECURITY_GROUP_IDS"].split(",")
      }.compact
    end

    def ec2_compute_resources_params
      {
        type: "EC2",
        allocation_strategy: compute.allocation_strategy,
        minv_cpus: compute.minv_cpus,
        maxv_cpus: compute.maxv_cpus,
        instance_types: compute.instance_types
      }
    end

    def fargate_compute_resources_params
      { type: "FARGATE" }
    end
  end
end
