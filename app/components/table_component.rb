# frozen_string_literal: true

class TableComponent < ViewComponent::Base
  attr_reader :collection, :columns

  class Column
    attr_reader :name, :header, :row_header, :value_proc
    def initialize(name, header: nil, row_header: false, &value_proc)
      @name = name
      @header = header || name.to_s.titleize
      @row_header = row_header
      @value_proc = value_proc
    end

    def value_for(item)
      if value_proc.present?
        value_proc.call(item)
      elsif item.respond_to?(name)
        item.send(name)
      else
        ""
      end
    end
  end

  def self.column(name, **options, &)
    Column.new(name, **options, &)
  end

  def initialize(collection:, columns:)
    @collection = collection
    @columns = columns
  end
end
