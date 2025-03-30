require 'rails_helper'

RSpec.describe ComputeEnvironment, type: :model do
  let(:compute_environment) { build(:compute_environment) }

  context "with validations" do
    it "is valid with valid attributes" do
      expect(compute_environment).to be_valid
    end

    it "is not valid without a name" do
      compute_environment.name = nil
      expect(compute_environment).not_to be_valid
    end

    it "is not valid without a status" do
      compute_environment.status = nil
      expect(compute_environment).not_to be_valid
    end

    it "is not valid without a compute_type" do
      compute_environment.compute_type = nil
      expect(compute_environment).not_to be_valid
    end

    it "is not valid with an invalid compute_type" do
      compute_environment.compute_type = "INVALID_TYPE"
      expect(compute_environment).not_to be_valid
    end

    it "is not valid without a min_vcpus" do
      compute_environment.min_vcpus = nil
      expect(compute_environment).not_to be_valid
    end

    it "is not valid without a max_vcpus" do
      compute_environment.max_vcpus = nil
      expect(compute_environment).not_to be_valid
    end

    it "is not valid with a min_vcpus greater than max_vcpus" do
      compute_environment.min_vcpus = 10
      compute_environment.max_vcpus = 5
      expect(compute_environment).not_to be_valid
    end
  end
end
