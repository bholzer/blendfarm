module Infrastructure
  module Batch
    module JobQueue
      class Serializer
        attr_reader :job_queue
        def initialize(job_queue)
          @job_queue = job_queue
        end

        def create_params
          {
            job_queue_name: job_queue.name,
            state: job_queue.class.states[job_queue.state],
            priority: job_queue.priority,
            compute_environment_order: job_queue.compute_environment_job_queues.map do |cejq|
              { compute_environment: cejq.compute_environment.arn, order: cejq.order }
            end
          }
        end

        def update_params
          create_params.tap do |params|
            params.delete(:job_queue_name)
            params[:job_queue] = job_queue.arn
          end
        end
      end
    end
  end
end
