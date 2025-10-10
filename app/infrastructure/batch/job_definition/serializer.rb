module Infrastructure
  module Batch
    module JobDefinition
      class Serializer
        attr_reader :job_definition
        def initialize(job_definition)
          @job_definition = job_definition
        end

        def register_params
          {
            job_definition_name: job_definition.name,
            type: "container",
            platform_capabilities: [ ::JobDefinition::PLATFORM_CAPABILITIES.first ],
            ecs_properties: {
              task_properties: [ {
                containers: [ {
                  name: job_definition.name,
                  image: job_definition.image,
                  command: job_definition.command,
                  environment: job_definition.environment.map { |key, value| { name: key, value: value } },
                  essential: true,
                  resource_requirements: resource_requirements
                } ],
                execution_role_arn: ENV["AWS_BATCH_TASK_EXECUTION_ROLE_ARN"],
                task_role_arn: ENV["AWS_BATCH_TASK_ROLE_ARN"],
                volumes: []
              } ]
            }
          }
        end

        private

        def resource_requirements
          resource_requirements = [
            {
              type: "MEMORY",
              value: job_definition.required_memory.to_s
            },
            {
              type: "VCPU",
              value: job_definition.required_cpus.to_s
            }
          ]

          if job_definition.required_gpus.to_i > 0
            resource_requirements << {
              type: "GPU",
              value: job_definition.required_gpus.to_s
            }
          end

          resource_requirements
        end
      end
    end
  end
end
