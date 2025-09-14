module Batch
  class ComputeEnvironmentsController < ApplicationController
    before_action :set_compute_environment, only: %i[show edit update destroy]

    def index
      @compute_environments = ComputeEnvironment.kept.order(name: :asc)
    end

    def show
    end

    def new
      raw_params = compute_environment_params
      compute_type = raw_params[:compute_type]&.to_sym || :ec2
      platform_class = ComputeEnvironment.platform_type_from_compute_type(compute_type)

      @compute_environment = ComputeEnvironment.new(
        raw_params.merge(
          platform_type: platform_class.name,
          platform: platform_class.new
        )
      )
    end

    def create
      compute_type = params.dig(:compute_environment, :compute_type)&.to_sym
      platform_class = ComputeEnvironment.platform_type_from_compute_type(compute_type)

      @compute_environment = ComputeEnvironment.new(
        platform_type: platform_class.name
      )

      @compute_environment.assign_attributes(compute_environment_params)

      respond_to do |format|
        if @compute_environment.save
          @compute_environment.infrastructure_create_later if params[:provision].present?
          format.html { redirect_to @compute_environment, notice: "Compute environment was successfully created." }
          format.json { render :show, status: :created, location: @compute_environment }
        else
          format.html { render :new, status: :unprocessable_entity }
          format.json { render json: @compute_environment.errors, status: :unprocessable_entity }
        end
      end
    end

    def edit
    end

    def update
      @compute_environment.update!(compute_environment_params)
      @compute_environment.infrastructure_update_later if params[:provision].present?

      respond_to do |format|
        format.html { redirect_to @compute_environment, notice: "Compute environment was successfully updated." }
        format.json { render :show, status: :ok, location: @compute_environment }
      end
    end

    def destroy
      @compute_environment.discard
      @compute_environment.infrastructure_delete_later

      respond_to do |format|
        format.html { redirect_to batch_compute_environments_path, status: :see_other, notice: "Compute environment was successfully destroyed." }
        format.json { head :no_content }
      end
    end

    private

    def set_compute_environment
      @compute_environment = ComputeEnvironment.find(params[:id])
    end

    def compute_environment_params
      ce_params = params.fetch(:compute_environment, {})
      platform_type = ComputeEnvironment.platform_type_from_compute_type(
        ce_params.fetch(:compute_type, ce_params.fetch(:compute_type, :ec2))
      )

      ce_params.permit(
        :name,
        :state,
        :compute_type,
        platform_attributes: platform_attributes.fetch(platform_type.name, [])
      )
    end

    def platform_attributes
      {
        "Ec2Platform" => [
          :allocation_strategy,
          :minv_cpus,
          :maxv_cpus,
          instance_types: []
        ],
        "FargatePlatform" => [
          :maxv_cpus
        ]
      }
    end
  end
end
