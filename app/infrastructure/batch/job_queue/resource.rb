module Infrastructure
  module Batch
    module JobQueue
      class Resource < BaseResource
        def self.client_class
          Aws::Batch::Client
        end

        def create
          with_lifecycle_error_handling do
            response = client.create_job_queue(serializer.create_params)
            handle_error("AWS returned unsuccessful response") unless response.successful?
            model.update!(arn: response.job_queue_arn)
          end
        end

        def update
          require_arn
          with_lifecycle_error_handling do
            response = client.update_job_queue(serializer.update_params)
            handle_error("AWS returned unsuccessful response") unless response.successful?
            model.update!(arn: response.job_queue_arn)
          end
        end

        def delete
          require_arn
          with_lifecycle_error_handling do
            client.update_job_queue(job_queue: model.arn, state: "DISABLED")
            wait_for_status("DISABLED", status_method: :state)
            wait_for_status("VALID", status_method: :status)
            client.delete_job_queue(job_queue: model.arn)
            model.update!(arn: nil, state: nil)
          end
        end

        def fetch
          require_arn
          with_generic_error_handling do
            client.describe_job_queues(job_queues: [ model.name ]).job_queues.first
          end
        end

        def sync
          require_arn
          with_generic_error_handling do
            jq = fetch
            handle_error("Job queue not found") unless jq.present?

            model.update!(
              priority: jq.priority,
              state: jq.state,
              status: jq.status,
              status_reason: jq.status_reason
            )
          end
        end
      end
    end
  end
end
