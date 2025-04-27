class SelectComponent < ViewComponent::Base
  attr_reader :form, :attribute, :options, :multiple, :html_options, :grouped

  def initialize(form:, attribute:, options:, multiple: false, **html_options)
    @form = form
    @attribute = attribute
    @options = options
    @multiple = multiple
    @html_options = html_options
    @grouped = options.is_a?(Hash)
  end

  def field_id
    form.field_id(attribute)
  end

  def field_name
    form.field_name(attribute, multiple: multiple)
  end

  def selected_values
    value = form.object.send(attribute)
    Array.wrap(value).map(&:to_s)
  end

  def stimulus_controller_data
    {
      controller: "select-component",
      select_component_multiple_value: multiple,
      select_component_selected_values_value: selected_values.to_json,
      select_component_options_value: formatted_options_for_stimulus.to_json,
      action: "click@window->select-component#hide"
    }
  end

  def wrapper_classes
    "relative #{html_options[:class]}"
  end

  def trigger_classes
    "relative w-full cursor-default rounded-md border border-gray-300 bg-white py-2 pl-3 pr-10 text-left shadow-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 sm:text-sm"
  end

  def dropdown_classes
    "absolute z-10 mt-1 max-h-60 w-full overflow-auto rounded-md bg-white py-1 text-base shadow-lg ring-1 ring-black ring-opacity-5 focus:outline-none sm:text-sm"
  end

  private

  def formatted_options_for_stimulus
    if grouped
      options.flat_map do |group_label, opts|
        opts.map { |text, value| { text: text, value: value.to_s, group: group_label } }
      end
    else
      options.map { |text, value| { text: text, value: value.to_s, group: nil } }
    end
  end
end
