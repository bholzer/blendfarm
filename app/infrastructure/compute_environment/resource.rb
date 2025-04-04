module Infrastructure
  module ComputeEnvironment
    class Resource < BaseResource
      def self.client_class
        Aws::Batch::Client
      end

      def create
        with_error_handling do
          response = @client.create_compute_environment(serializer.create_params)
          handle_error("AWS returned unsuccessful response") unless response.successful?
          model.update!(arn: response.compute_environment_arn)
        end
      end

      def update
        require_arn
        with_error_handling do
          response = @client.update_compute_environment(serializer.update_params)
          handle_error("AWS returned unsuccessful response for update") unless response.successful?
          model.update!(arn: response.compute_environment_arn)
        end
      end

      def delete
        require_arn
        with_error_handling do
          client.update_compute_environment(compute_environment: model.arn, state: "DISABLED")
          wait_for_status("DISABLED", status_method: :state)
          wait_for_status("VALID", status_method: :status)
          client.delete_compute_environment(compute_environment: model.arn)
          model.update!(arn: nil, state: nil)
        end
      end

      def fetch
        require_arn
        with_error_handling do
          client.describe_compute_environments(compute_environments: [ model.arn ])
            .compute_environments
            .first
        end
      end

      def sync
        require_arn
        with_error_handling do
          environment = fetch
          handle_error("Compute environment not found") unless environment.present?

          model.update!(state: model.class.states.key(environment.state))
        end
      end
    end
  end
end
