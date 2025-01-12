class Projects::AssetsController < ApplicationController
  before_action :set_project
  def index
    @assets = @project.assets
  end

  private
    def set_project
      @project = current_user.projects.find(params[:project_id])
    end
end
