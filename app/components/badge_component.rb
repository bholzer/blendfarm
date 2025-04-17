# frozen_string_literal: true

class BadgeComponent < ViewComponent::Base
  BASE_CLASSES = "inline-flex items-center rounded-xl px-2 py-1 text-xs font-medium ring-2 ring-inset"
  DEFAULT_SCHEME = :default
  SCHEMES = {
    DEFAULT_SCHEME => "bg-neutral-100 text-neutral-700 ring-neutral-600 dark:bg-neutral-950 dark:text-neutral-400 dark:ring-neutral-600",
    :success => "bg-green-100 text-green-700 ring-green-600 dark:bg-green-950 dark:text-green-400 dark:ring-green-600",
    :danger => "bg-red-100 text-red-700 ring-red-600 dark:bg-red-950 dark:text-red-400 dark:ring-red-600",
    :warning => "bg-yellow-100 text-yellow-700 ring-yellow-600 dark:bg-yellow-950 dark:text-yellow-400 dark:ring-yellow-600"
  }

  def initialize(scheme: DEFAULT_SCHEME)
    @scheme = scheme
    @classes = [ BASE_CLASSES, SCHEMES.fetch(scheme, SCHEMES[DEFAULT_SCHEME]) ].compact.join(" ")
  end

  def call
    content_tag(:span, class: @classes) do
      content
    end
  end
end
