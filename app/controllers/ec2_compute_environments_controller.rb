class Ec2ComputeEnvironmentsController < ApplicationController
  before_action :set_compute_environment, only: %i[show edit update]
  before_action :require_ec2_platform, only: %i[show edit update]

  def index
    @compute_environments = ComputeEnvironment.where(platform_type: "Ec2Platform")
  end

  def show
  end

  def new
    @compute_environment = ComputeEnvironment.new(platform: Ec2Platform.new)
    render "compute_environments/new"
  end

  def create
    @compute_environment = ComputeEnvironment.new(ec2_compute_environment_params)

    respond_to do |format|
      if @compute_environment.save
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
    respond_to do |format|
      if @compute_environment.update(ec2_compute_environment_params)
        format.html { redirect_to @compute_environment, notice: "Compute environment was successfully updated." }
        format.json { render :show, status: :ok, location: @compute_environment }
      else
        format.html { render :edit, status: :unprocessable_entity }
        format.json { render json: @compute_environment.errors, status: :unprocessable_entity }
      end
    end
  end

  private

  def require_ec2_platform
    redirect_to compute_environments_path unless @compute_environment.platform.is_a?(Ec2Platform)
  end

  def set_compute_environment
    @compute_environment = ComputeEnvironment.find(params[:id])
  end

  def ec2_compute_environment_params
    params.require(:compute_environment).permit(
      :name,
      :state,
      platform_attributes: [
        :allocation_strategy,
        :minv_cpus,
        :maxv_cpus,
        :instance_types
      ]
    ).merge(platform_type: "Ec2Platform")
  end
end
