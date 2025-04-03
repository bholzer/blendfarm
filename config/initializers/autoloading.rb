module Infrastructure; end

Rails.autoloaders.main.push_dir("#{Rails.root}/app/infrastructure", namespace: Infrastructure)
