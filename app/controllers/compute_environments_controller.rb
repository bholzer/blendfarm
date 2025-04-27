class ComputeEnvironmentsController < ApplicationController
  before_action :set_compute_environment, only: %i[show edit update destroy]

  def index
    @compute_environments = ComputeEnvironment.kept.order(name: :asc)
  end

  def show
  end

  def new
    @compute_environment = ComputeEnvironment.new(platform: Ec2Platform.new)
  end

  def create
    @compute_environment = ComputeEnvironment.new(compute_environment_params)

    respond_to do |format|
      if @compute_environment.save
        @compute_environment.infrastructure_create_later if params[:provision].present?
        format.html { redirect_to @compute_environment, notice: "EC2 compute environment was successfully created." }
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
      format.html { redirect_to compute_environments_path, status: :see_other, notice: "Compute environment was successfully destroyed." }
      format.json { head :no_content }
    end
  end

  private

  def set_compute_environment
    @compute_environment = ComputeEnvironment.find(params[:id])
  end

  def compute_environment_params
    platform_type = params[:compute_environment][:platform_type]

    params.require(:compute_environment).permit(
      :name,
      :state,
      :platform_type,
      platform_attributes: platform_attributes[platform_type]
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
