module Aws
  class JobDefinitionSerializer
    attr_reader :job_definition
    def initialize(job_definition)
      @job_definition = job_definition
    end

    def register_params
      {
        job_definition_name: job_definition.name,
        type: "container",
        platform_capabilities: JobDefinition::PLATFORM_CAPABILITIES

      }
    end
  end
end
