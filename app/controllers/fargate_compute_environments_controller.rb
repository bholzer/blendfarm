class FargateComputeEnvironmentsController < ApplicationController
  before_action :set_compute_environment, only: %i[show edit update]
  before_action :require_fargate_platform, only: %i[show edit update]

  def index
    @compute_environments = ComputeEnvironment.where(platform_type: "FargatePlatform")
  end

  def show
  end

  def new
    @compute_environment = ComputeEnvironment.new(platform: FargatePlatform.new)
  end

  def create
    @compute_environment = ComputeEnvironment.new(fargate_compute_environment_params)

    respond_to do |format|
      if @compute_environment.save
        format.html { redirect_to @compute_environment, notice: "Fargate compute environment was successfully created." }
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
    respond_to do |format|
      if @compute_environment.update(fargate_compute_environment_params)
        format.html { redirect_to @compute_environment, notice: "Compute environment was successfully updated." }
        format.json { render :show, status: :ok, location: @compute_environment }
      else
        format.html { render :edit, status: :unprocessable_entity }
        format.json { render json: @compute_environment.errors, status: :unprocessable_entity }
      end
    end
  end

  private

  def require_fargate_platform
    redirect_to compute_environments_path unless @compute_environment.platform.is_a?(FargatePlatform)
  end

  def set_compute_environment
    @compute_environment = ComputeEnvironment.find(params[:id])
  end

  def fargate_compute_environment_params
    params.require(:compute_environment).permit(
      :name,
      :state,
      platform_attributes: [ :maxv_cpus ]
    ).merge(platform_type: "FargatePlatform")
  end
end
