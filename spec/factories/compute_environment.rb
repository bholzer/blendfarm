FactoryBot.define do
  factory :compute_environment do
    name { "rendering-env-#{SecureRandom.hex(4)}" }
    compute_type { "EC2" }
    state { "ENABLED" }
    instance_types { [ "t4g.small" ] }
    allocation_strategy { "BEST_FIT_PROGRESSIVE" }
    maxv_cpus { 16 }
  end
end
