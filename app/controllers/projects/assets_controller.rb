class Projects::AssetsController < ApplicationController
  before_action :set_project
  def index
    @assets = @project.assets.includes(:file_attachment)
  end

  def create
    if params[:files].present?
      files_created = 0
      params[:files].each do |file|
        @project.assets.create!(file: file)
        files_created += 1
      end
      redirect_to project_assets_path(@project),
                  notice: pluralize(files_created, "file") + " added successfully"
    else
      redirect_to project_assets_path(@project), alert: "No files selected"
    end
  end

  def destroy
    @asset = @project.assets.find(params[:id])
    @asset.destroy
    redirect_to project_assets_path(@project), notice: "File removed successfully"
  end

  private
    def set_project
      @project = current_user.projects.find(params[:project_id])
    end
end
