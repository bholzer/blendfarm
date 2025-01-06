require 'rails_helper'

RSpec.describe User, type: :model do
  context "with validations" do
    let (:user) { build(:user) }

    it "is valid with valid attributes" do
      expect(user).to be_valid
    end

    it "is not valid without an email" do
      user.email = nil
      expect(user).to_not be_valid
    end

    it "is not valid without a password" do
      user.password = nil
      expect(user).to_not be_valid
    end

    it "is not valid if the password and password confirmation do not match" do
      user.password = "somepass123"
      user.password_confirmation = "otherpass123"
      expect(user).to_not be_valid
    end

    it "is not valid with a duplicate email" do
      user.save
      expect { create(:user, email: user.email) }.to raise_error(ActiveRecord::RecordInvalid)
    end
  end
end
