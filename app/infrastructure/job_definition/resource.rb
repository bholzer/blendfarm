module Infrastructure
  module JobDefinition
    class Resource < BaseResource
      def self.client_class
        Aws::Batch::Client
      end

      def create
        with_error_handling do
          response = client.register_job_definition(serializer.register_params)
          handle_error("AWS returned unsuccessful response") unless response.successful?
          model.update!(arn: response.job_definition_arn, revision: response.revision)
        end
      end

      def delete
        require_arn
        with_error_handling do
          response = client.deregister_job_definition(job_definition: model.arn)
          handle_error("AWS returned unsuccessful response") unless response.successful?
          model.update!(arn: nil, revision: nil)
        end
      end

      def update
        require_arn
        create
      end

      def fetch
        require_arn
        with_error_handling do
          client.describe_job_definitions(job_definitions: [ model.arn ]).job_definitions.first
        end
      end

      def sync
        require_arn
        with_error_handling do
          jd = fetch
          handle_error("Job definition not found") unless jd.present?

          # For now, we only support one container per job definition
          container = jd.ecs_properties.task_properties.first.containers.first
          model.update!(
            image: container.image,
            command: container.command,
            environment: container.environment.map { |e| [ e.name, e.value ] }.to_h,
            required_memory: container.resource_requirements.find { |r| r.type == "MEMORY" }&.value,
            required_cpus: container.resource_requirements.find { |r| r.type == "VCPU" }&.value,
            required_gpus: container.resource_requirements.find { |r| r.type == "GPU" }&.value,
            revision: jd.revision,
          )
        end
      end
    end
  end
end
