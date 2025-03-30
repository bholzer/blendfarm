FactoryBot.define do
  factory :ec2_platform do
    instance_types { [ "t4g.small" ] }
    allocation_strategy { "BEST_FIT_PROGRESSIVE" }
    minv_cpus { 0 }
    maxv_cpus { 16 }
  end

  factory :fargate_platform do
    maxv_cpus { 16 }
  end

  factory :compute_environment do
    name { "rendering-env-#{SecureRandom.hex(4)}" }
    state { "ENABLED" }
    platform factory: :ec2_platform
  end
end
