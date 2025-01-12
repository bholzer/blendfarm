class Projects::AssetsController < ApplicationController
  before_action :set_project
  def index
    @assets = @project.assets
  end

  def create
    Rails.logger.info params
    asset_params.each do |asset|
      @project.assets.attach(asset)
    end
  end

  private
    def set_project
      @project = current_user.projects.find(params[:project_id])
    end

    def asset_params
      params.expect(assets: [])
    end
end
