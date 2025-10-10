module Infrastructure
  module Batch
    module ComputeEnvironment
      class Resource < BaseResource
        def self.client_class
          Aws::Batch::Client
        end

        def create
          with_lifecycle_error_handling do
            model.infrastructure_provisioning!
            response = @client.create_compute_environment(serializer.create_params)
            raise response.error if response.error
            model.update!(
              arn: response.compute_environment_arn,
              infrastructure_status: :provisioned,
              infrastructure_status_message: "Provisioned successfully"
            )
          end
        end

        def update
          require_arn
          with_lifecycle_error_handling do
            model.infrastructure_updating!
            response = @client.update_compute_environment(serializer.update_params)
            raise response.error if response.error
            model.update!(
              infrastructure_status: :provisioned,
              infrastructure_status_message: "Updated successfully"
            )
          end
        end

        def delete
          require_arn
          with_lifecycle_error_handling do
            model.infrastructure_deprovisioning!
            client.update_compute_environment(compute_environment: model.arn, state: "DISABLED")
            wait_for_status("DISABLED", status_method: :state)
            wait_for_status("VALID", status_method: :status)
            client.delete_compute_environment(compute_environment: model.arn)
            model.update!(
              arn: nil,
              state: :disabled,
              infrastructure_status: :unprovisioned,
              infrastructure_status_message: "Deleted successfully"
            )
          end
        end

        def fetch
          require_arn
          with_generic_error_handling do
            client.describe_compute_environments(compute_environments: [ model.arn ])
              .compute_environments
              .first
          end
        end

        def sync
          require_arn
          with_generic_error_handling do
            environment = fetch
            handle_error("Compute environment not found") unless environment.present?

            model.update!(state: model.class.states.key(environment.state))
          end
        end
      end
    end
  end
end
