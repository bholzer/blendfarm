require "json"
module Batch
  class JobDefinitionsController < ApplicationController
    before_action :set_job_definition, only: %i[show edit update destroy]
    before_action :command_to_array, only: %i[create update]

    def index
      @job_definitions = JobDefinition.kept.order(name: :asc)
    end

    def show
    end

    def new
      @job_definition = JobDefinition.new
    end

    def create
      @job_definition = JobDefinition.new(job_definition_params)
      respond_to do |format|
        if @job_definition.save
          @job_definition.infrastructure_create_later if params[:provision].present?
          format.html { redirect_to @job_definition, notice: "Job definition was successfully created." }
          format.json { render :show, status: :created, location: @job_definition }
        else
          format.html { render :new, status: :unprocessable_entity }
          format.json { render json: @job_definition.errors, status: :unprocessable_entity }
        end
      end
    end

    def edit
    end

    def update
      @job_definition.update!(job_definition_params)
      @job_definition.infrastructure_update_later if params[:provision].present?

      respond_to do |format|
        format.html { redirect_to @job_definition, notice: "Job definition was successfully updated." }
        format.json { render :show, status: :ok, location: @job_definition }
      end
    end

    def destroy
      @job_definition.discard
      @job_definition.infrastructure_delete_later

      respond_to do |format|
        format.html { redirect_to job_definitions_url, notice: "Job definition was successfully destroyed." }
        format.json { head :no_content }
      end
    end

    private

    def set_job_definition
      @job_definition = JobDefinition.find(params[:id])
    end

    def job_definition_params
      params.require(:job_definition).permit(:name, :image, :environment, :required_memory, :required_cpus, :required_gpus, command: [])
    end

    def command_to_array
      command_param = params[:job_definition][:command]
      return unless command_param.is_a?(String)

      begin
        parsed_command = JSON.parse(command_param)
        params[:job_definition][:command] = parsed_command.is_a?(Array) ? parsed_command : nil
      rescue JSON::ParserError
        params[:job_definition][:command] = nil
      end
    end
  end
end
