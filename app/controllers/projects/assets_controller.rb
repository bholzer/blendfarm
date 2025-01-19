class Projects::AssetsController < ApplicationController
  before_action :set_project
  def index
    @assets = @project.assets
  end

  def create
    Rails.logger.debug "Asset params: #{asset_params}"
    @project.update(assets: asset_params)
  end

  private
    def set_project
      @project = current_user.projects.find(params[:project_id])
    end

    def asset_params
      params.expect(assets: [])
    end
end
