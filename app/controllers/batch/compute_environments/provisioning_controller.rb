module Batch
  module ComputeEnvironments
    class ProvisioningController < ApplicationController
      before_action :set_compute_environment, only: %i[create update destroy]

      def create
        @compute_environment.infrastructure_create_later
        respond_to do |format|
          format.html { redirect_to @compute_environment, notice: "Compute environment provisioning queued." }
          format.json { head :ok }
        end
      end

      def update
        @compute_environment.infrastructure_update_later
        respond_to do |format|
          format.html { redirect_to @compute_environment, notice: "Compute environment update queued." }
          format.json { head :ok }
        end
      end

      def destroy
        @compute_environment.infrastructure_delete_later
        respond_to do |format|
          format.html { redirect_to @compute_environment, notice: "Compute environment deletion queued." }
          format.json { head :ok }
        end
      end

      private

      def set_compute_environment
        @compute_environment = ComputeEnvironment.find(params[:compute_environment_id])
      end
    end
  end
end
