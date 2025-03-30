require 'rails_helper'

RSpec.describe ComputeEnvironmentProvisioner do
  let(:model) { build(:compute_environment, name: 'test-env', arn: nil) }
  let(:aws_client) { instance_double(Aws::Batch::Client) }
  let(:provisioner) { described_class.new(model) }

  before do
    allow(Aws::Batch::Client).to receive(:new).and_return(aws_client)
    # Replace the actual provisioner's client with our double
    provisioner.instance_variable_set(:@client, aws_client)
  end

  describe '#provision' do
    let(:serializer) { instance_double(Aws::ComputeEnvironmentSerializer) }
    let(:create_params) { { compute_environment_name: 'test-env' } }
    let(:response) { double('AWS Response', successful?: true, compute_environment_arn: 'arn:aws:batch:test-env') }

    before do
      allow(Aws::ComputeEnvironmentSerializer).to receive(:new).with(model).and_return(serializer)
      allow(serializer).to receive(:create_params).and_return(create_params)
    end

    context 'when provisioning succeeds' do
      before do
        allow(aws_client).to receive(:create_compute_environment).with(create_params).and_return(response)
      end

      it 'updates the model with ARN and status' do
        expect(model).to receive(:update!).with(
          arn: 'arn:aws:batch:test-env',
          provisioning_status: 'provisioned',
          provisioning_status_reason: 'Provisioned successfully'
        )

        result = provisioner.provision
        expect(result).to eq(response)
      end
    end

    context 'when AWS throws an exception' do
      before do
        allow(aws_client).to receive(:create_compute_environment)
          .and_raise(Aws::Batch::Errors::ServiceError.new(nil, 'AWS error'))
      end

      it 'handles the error and updates the status' do
        expect(model).to receive(:update).with(
          provisioning_status: 'error',
          provisioning_status_reason: 'AWS Batch error: AWS error'
        )

        expect { provisioner.provision }.to raise_error(ComputeEnvironmentProvisioner::ProvisioningError)
      end
    end
  end

  describe '#update' do
    let(:serializer) { instance_double(Aws::ComputeEnvironmentSerializer) }
    let(:update_params) { { compute_environment: 'arn:aws:batch:test-env' } }
    let(:response) { double('AWS Response', successful?: true) }

    before do
      model.arn = 'arn:aws:batch:test-env'
      allow(Aws::ComputeEnvironmentSerializer).to receive(:new).with(model).and_return(serializer)
      allow(serializer).to receive(:update_params).and_return(update_params)
    end

    context 'when the model has no ARN' do
      before { model.arn = nil }

      it 'returns without making API calls' do
        expect(aws_client).not_to receive(:update_compute_environment)
        provisioner.update
      end
    end

    context 'when updating succeeds' do
      before do
        allow(aws_client).to receive(:update_compute_environment).with(update_params).and_return(response)
      end

      it 'returns the AWS response' do
        result = provisioner.update
        expect(result).to eq(response)
      end
    end
  end

  describe '#deprovision' do
    let(:response) { double('AWS Response', successful?: true) }

    before do
      model.arn = 'arn:aws:batch:test-env'
      allow(aws_client).to receive(:update_compute_environment).and_return(double(successful?: true))
      allow(aws_client).to receive(:delete_compute_environment).and_return(response)

      # Stub the wait_for_compute_environment_status method to avoid actual waiting
      allow(provisioner).to receive(:wait_for_compute_environment_status)
    end

    context 'when the model has no ARN' do
      before { model.arn = nil }

      it 'returns without making API calls' do
        expect(aws_client).not_to receive(:update_compute_environment)
        expect(aws_client).not_to receive(:delete_compute_environment)
        provisioner.deprovision
      end
    end

    context 'when deprovisioning succeeds' do
      it 'disables, waits, then deletes the environment' do
        expect(aws_client).to receive(:update_compute_environment).with(
          compute_environment: model.arn,
          state: ComputeEnvironment.states['disabled']
        )

        expect(provisioner).to receive(:wait_for_compute_environment_status).with('VALID')

        expect(aws_client).to receive(:delete_compute_environment).with(
          compute_environment: model.arn
        ).and_return(response)

        expect(model).to receive(:update!).with(
          arn: nil,
          state: 'disabled',
          provisioning_status: 'deprovisioned',
          provisioning_status_reason: 'Deprovisioned successfully'
        )

        provisioner.deprovision
      end
    end
  end

  describe '#exists?' do
    context 'when the model has no ARN' do
      before { model.arn = nil }

      it 'returns false without making API calls' do
        expect(aws_client).not_to receive(:describe_compute_environments)
        expect(provisioner.exists?).to be false
      end
    end

    context 'when the compute environment exists' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .with(compute_environments: [ model.arn ])
          .and_return(double(compute_environments: [ double ]))
      end

      it 'returns true' do
        expect(provisioner.exists?).to be true
      end
    end

    context 'when the compute environment does not exist' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .with(compute_environments: [ model.arn ])
          .and_return(double(compute_environments: []))
      end

      it 'returns false' do
        expect(provisioner.exists?).to be false
      end
    end

    context 'when AWS returns "not found" error' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .and_raise(Aws::Batch::Errors::ClientException.new(nil, 'not found'))
      end

      it 'returns false' do
        expect(provisioner.exists?).to be false
      end
    end

    context 'when AWS returns other error' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .and_raise(Aws::Batch::Errors::ClientException.new(nil, 'other error'))
      end

      it 'raises the error' do
        expect { provisioner.exists? }.to raise_error(Aws::Batch::Errors::ClientException)
      end
    end
  end

  describe '#sync' do
    context 'when the model has no ARN' do
      before { model.arn = nil }

      it 'returns without making API calls' do
        expect(aws_client).not_to receive(:describe_compute_environments)
        provisioner.sync
      end
    end

    context 'when the compute environment exists in AWS' do
      let(:aws_env) do
        double(
          state: 'ENABLED',
          status: 'VALID',
          status_reason: 'Everything is working'
        )
      end

      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .with(compute_environments: [ model.arn ])
          .and_return(double(compute_environments: [ aws_env ]))

        allow(ComputeEnvironment).to receive(:states).and_return({ 'enabled' => 'ENABLED' })
      end

      it 'updates the model with AWS state' do
        expect(model).to receive(:update!).with(
          state: 'enabled',
          provisioning_status: 'valid',
          provisioning_status_reason: 'Everything is working'
        )

        provisioner.sync
      end
    end

    context 'when the compute environment does not exist in AWS' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .with(compute_environments: [ model.arn ])
          .and_return(double(compute_environments: []))
      end

      it 'updates the model with error status' do
        expect(model).to receive(:update!).with(
          provisioning_status: 'sync_error',
          provisioning_status_reason: 'AWS Batch Compute Environment not found',
          arn: nil
        )

        provisioner.sync
      end
    end

    context 'when AWS throws an exception' do
      before do
        model.arn = 'arn:aws:batch:test-env'
        allow(aws_client).to receive(:describe_compute_environments)
          .and_raise(StandardError.new('Connection error'))
      end

      it 'logs and re-raises the error' do
        expect(Rails.logger).to receive(:error).at_least(:once)
        expect { provisioner.sync }.to raise_error(StandardError)
      end
    end
  end

  describe '#wait_for_compute_environment_status' do
    let(:target_status) { 'VALID' }

    before do
      model.arn = 'arn:aws:batch:test-env'
      # Make the method public for testing
      provisioner.class.send(:public, :wait_for_compute_environment_status)
    end

    context 'when the environment reaches the target status immediately' do
      before do
        allow(aws_client).to receive(:describe_compute_environments)
          .and_return(double(
            compute_environments: [ double(status: target_status) ]
          ))
      end

      it 'returns without waiting' do
        expect(provisioner).not_to receive(:sleep)
        provisioner.wait_for_compute_environment_status(target_status, 30, 0)
      end
    end

    context 'when the environment reaches the target status after retries' do
      before do
        call_count = 0
        allow(aws_client).to receive(:describe_compute_environments) do
          call_count += 1
          status = call_count >= 3 ? target_status : 'UPDATING'
          double(compute_environments: [ double(status: status) ])
        end

        # Avoid actual sleeping in tests
        allow(provisioner).to receive(:sleep)
      end

      it 'retries until the target status is reached' do
        expect(aws_client).to receive(:describe_compute_environments).exactly(3).times
        provisioner.wait_for_compute_environment_status(target_status)
      end
    end

    context 'when the environment is not found' do
      before do
        allow(aws_client).to receive(:describe_compute_environments)
          .and_return(double(compute_environments: []))
      end

      it 'raises an error' do
        expect { provisioner.wait_for_compute_environment_status(target_status) }
          .to raise_error(/Compute environment not found/)
      end
    end

    context 'when max attempts are exceeded' do
      before do
        allow(aws_client).to receive(:describe_compute_environments)
          .and_return(double(
            compute_environments: [ double(status: 'UPDATING') ]
          ))

        # Avoid actual sleeping in tests
        allow(provisioner).to receive(:sleep)
      end

      it 'raises a timeout error' do
        expect { provisioner.wait_for_compute_environment_status(target_status, 2) }
          .to raise_error(/Timed out waiting/)
      end
    end
  end
end
