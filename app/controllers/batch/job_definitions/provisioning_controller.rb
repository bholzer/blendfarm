module Batch
  module JobDefinitions
    class ProvisioningController < ApplicationController
      before_action :set_job_definition, only: %i[create update destroy]

      def create
        @job_definition.infrastructure_create_later
        respond_to do |format|
          format.html { redirect_to @job_definition, notice: "Job definition provisioning queued." }
          format.json { head :ok }
        end
      end

      def update
        @job_definition.infrastructure_update_later
        respond_to do |format|
          format.html { redirect_to @job_definition, notice: "Job definition update queued." }
          format.json { head :ok }
        end
      end

      def destroy
        @job_definition.infrastructure_delete_later
        respond_to do |format|
          format.html { redirect_to @job_definition, notice: "Job definition deletion queued." }
          format.json { head :ok }
        end
      end

      private

      def set_job_definition
        @job_definition = JobDefinition.find(params[:job_definition_id])
      end
    end
  end
end
