module Batch
  class JobQueuesController < ApplicationController
    before_action :set_job_queue, only: %i[show edit update destroy]

    def index
      @job_queues = JobQueue.kept.order(name: :asc)
    end

    def show
    end

    def new
      @job_queue = JobQueue.new
    end

    def create
      @job_queue = JobQueue.new(job_queue_params)
      respond_to do |format|
        if @job_queue.save
          @job_queue.infrastructure_create_later if params[:provision].present?
          format.html { redirect_to @job_queue, notice: "Job queue was successfully created." }
          format.json { render :show, status: :created, location: @job_queue }
        else
          format.html { render :new, status: :unprocessable_entity }
          format.json { render json: @job_queue.errors, status: :unprocessable_entity }
        end
      end
    end

    def edit
    end

    def update
      @job_queue.update!(job_queue_params)
      @job_queue.infrastructure_update_later if params[:provision].present?

      respond_to do |format|
        format.html { redirect_to @job_queue, notice: "Job queue was successfully updated." }
        format.json { render :show, status: :ok, location: @job_queue }
      end
    end

    def destroy
      @job_queue.discard
      @job_queue.infrastructure_delete_later

      respond_to do |format|
        format.html { redirect_to job_queues_url, notice: "Job queue was successfully destroyed." }
        format.json { head :no_content }
      end
    end

    private

    def set_job_queue
      @job_queue = JobQueue.find(params[:id])
    end

    def job_queue_params
      params.require(:job_queue).permit(:name, :priority, :state, compute_environment_ids: [])
    end
  end
end
