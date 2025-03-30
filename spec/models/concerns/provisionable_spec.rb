require 'rails_helper'

# Test class to include our concern
class TestModel
  include Provisionable
end

# Matching provisioner class
class TestModelProvisioner
  attr_reader :model

  def initialize(model)
    @model = model
  end

  def provision
    "provision called"
  end

  def update
    "update called"
  end

  def deprovision
    "deprovision called"
  end

  def exists?
    "exists? called"
  end

  def sync
    "sync called"
  end
end

RSpec.describe Provisionable do
  let(:test_model) { TestModel.new }

  describe '#provisioner' do
    it 'finds and initializes the correct provisioner class' do
      expect(test_model.provisioner).to be_instance_of(TestModelProvisioner)
      expect(test_model.provisioner.model).to eq(test_model)
    end
  end

  describe 'delegated methods' do
    it '#provision delegates to provisioner.provision' do
      expect(test_model.provisioner).to receive(:provision)
      test_model.provision
    end

    it '#provision_update delegates to provisioner.update' do
      expect(test_model.provisioner).to receive(:update)
      test_model.provision_update
    end

    it '#deprovision delegates to provisioner.deprovision' do
      expect(test_model.provisioner).to receive(:deprovision)
      test_model.deprovision
    end

    it '#provision_exists? delegates to provisioner.exists?' do
      expect(test_model.provisioner).to receive(:exists?)
      test_model.provision_exists?
    end

    it '#provision_sync delegates to provisioner.sync' do
      expect(test_model.provisioner).to receive(:sync)
      test_model.provision_sync
    end
  end
end
