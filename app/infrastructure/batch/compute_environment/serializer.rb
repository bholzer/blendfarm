module Infrastructure
  module Batch
    module ComputeEnvironment
      class Serializer
        attr_reader :compute_environment, :platform
        def initialize(compute_environment)
          @compute_environment = compute_environment
          @platform = compute_environment.platform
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
          resource_params = case platform
          when Ec2Platform
            ec2_platform_params
          when FargatePlatform
            fargate_platform_params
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

        def ec2_platform_params
          {
            type: ec2_resource_type,
            allocation_strategy: platform.allocation_strategy,
            minv_cpus: platform.minv_cpus,
            maxv_cpus: platform.maxv_cpus,
            instance_types: platform.instance_types
          }
        end

        def ec2_resource_type
          compute_environment.ec2_spot? ? "SPOT" : "EC2"
        end

        def fargate_platform_params
          {
            type: "FARGATE",
            maxv_cpus: platform.maxv_cpus
          }
        end
      end
    end
  end
end
