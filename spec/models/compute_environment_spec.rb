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
  end
end
