Rails.application.routes.draw do
  resources :projects
  devise_for :users, controllers: {
    sessions: "users/sessions",
    registrations: "users/registrations"
  }

  # Reveal health status on /up that returns 200 if the app boots with no exceptions, otherwise 500.
  # Can be used by load balancers and uptime monitors to verify that the app is live.
  get "up" => "rails/health#show", as: :rails_health_check

  resources :projects do
    resources :jobs
    resources :assets, controller: "projects/assets"
  end

  resources :compute_environments do
    resources :provisioning, controller: "compute_environments/provisioning"
  end

  # resources :job_definitions do
  #   resources :provisioning, controller: "job_definitions/provisioning"
  # end

  # Defines the root path route ("/")
  root "home#index"
end
