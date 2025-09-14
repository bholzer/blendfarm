module Batch
  module JobQueues
    class ProvisioningController < ApplicationController
      before_action :set_job_queue, only: %i[create update destroy]

      def create
        @job_queue.infrastructure_create_later
        respond_to do |format|
          format.html { redirect_to @job_queue, notice: "Job queue provisioning queued." }
          format.json { head :ok }
        end
      end

      def update
        @job_definition.infrastructure_update_later
        respond_to do |format|
          format.html { redirect_to @job_queue, notice: "Job queue update queued." }
          format.json { head :ok }
        end
      end

      def destroy
        @job_definition.infrastructure_delete_later
        respond_to do |format|
          format.html { redirect_to @job_queue, notice: "Job queue deletion queued." }
          format.json { head :ok }
        end
      end

      private

      def set_job_queue
        @job_queue = JobQueue.find(params[:job_queue_id])
      end
    end
  end
end
