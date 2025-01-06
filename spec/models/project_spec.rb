require 'rails_helper'

RSpec.describe Project, type: :model do
  let (:project) { build(:project) }

  context "with validations" do
    let (:project) { build(:project) }

    it "is valid with valid attributes" do
      expect(project).to be_valid
    end

    it "is not valid without a name" do
      project.name = nil
      expect(project).to_not be_valid
    end

    it "is not valid without a user" do
      project.user = nil
      expect(project).to_not be_valid
    end
  end
end
