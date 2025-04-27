module Infrastructure
  class BaseResource
    class ResourceError < StandardError; end

    attr_reader :model
    protected attr_reader :client, :serializer
    def initialize(model, client: nil, serializer: nil)
      @model = model
      @client = client || self.class.client_class.new
      @serializer = serializer || self.class.serializer_class.new(model)
    end

    def create
      raise "Concrete subclass must implement #create"
    end

    def fetch
      raise "Concrete subclass must implement #describe"
    end

    def update
      raise "Concrete subclass must implement #update"
    end

    def delete
      raise "Concrete subclass must implement #delete"
    end

    def sync
      raise "Concrete subclass must implement #sync"
    end

    def exists?
      fetch.present?
    end

    protected

    def self.serializer_class
      "#{self.name.deconstantize}::Serializer".constantize
    end

    def self.client_class
      raise "Concrete subclass must implement #client_class"
    end

    def require_arn
      if model.arn.blank?
        handle_error("ARN is required for #{self.class.name} #{model.name}")
      end
    end

    def wait_for_status(target_status, status_method: :status, max_attempts: 30, delay: 3)
      attempts = 0

      loop do
        resource = fetch
        raise ResourceError, "Resource not found" if resource.nil?
        Rails.logger.info("Resource status: #{resource.inspect}")
        break if resource.send(status_method) == target_status

        attempts += 1
        if attempts >= max_attempts
          raise ResourceError, "Timed out waiting for status: #{target_status}"
        end

        sleep(delay)
      end
    end

    def with_lifecycle_error_handling
      yield
    rescue Aws::Errors::ServiceError => e
      handle_lifecycle_error("AWS operation failed: #{e.message}", exception: e)
    rescue => e
      handle_lifecycle_error("Unexpected error during lifecycle operation: #{e.message}", exception: e)
    end

    def with_generic_error_handling
      yield
    rescue Aws::Errors::ServiceError => e
      handle_generic_error("Unexpected AWS error: #{e.message}", exception: e)
    rescue => e
      handle_generic_error("Unexpected error: #{e.message}", exception: e)
    end

    def handle_generic_error(message, exception: nil)
      log_error(message, exception)
      raise ResourceError, message
    end

    private

    def handle_lifecycle_error(message, exception: nil)
      begin
        model.update_columns(infrastructure_status: :error, infrastructure_status_message: message)
      rescue => update_error
        Rails.logger.error("Failed to update model status on lifecycle error: #{update_error.message}")
      end

      handle_generic_error(message, exception: exception)
    end

    def log_error(message, exception)
       Rails.logger.error("Infrastructure Error: #{message} for #{model.class.name} ID #{model.id}")
       Rails.logger.error(exception.backtrace.join("\n")) if exception && exception.backtrace
    end
  end
end
