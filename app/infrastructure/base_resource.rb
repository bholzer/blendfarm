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

    def with_error_handling
      yield
    rescue Aws::Errors::ServiceError => e
      handle_error("AWS error: #{e.message}", e)
    rescue => e
      handle_error("Unexpected error: #{e.message}", e)
    end

    def handle_error(message, exception = nil)
      Rails.logger.error(message)
      Rails.logger.error(exception.backtrace.join("\n")) if exception
      raise ResourceError, message
    end
  end
end
