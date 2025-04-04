module ApplicationHelper
  def button_link_to(name = nil, url = nil, style: :primary, **options)
    base_classes = "rounded-lg py-2 px-4 text-white"
    variants = {
      primary: "bg-blue-600 hover:bg-blue-700",
      secondary: "bg-gray-600 hover:bg-gray-700",
      danger: "bg-red-600 hover:bg-red-700"
    }

    variant_classes = variants.fetch(style, variants[:primary])

    options[:class] = [
      base_classes,
      variant_classes,
      options[:class]
    ].compact.join(" ")

    link_to(name, url, options)
  end

  def badge(content, variant: :indigo)
    base_classes = "inline-flex items-center rounded-xl px-2 py-1 text-xs font-medium ring-2 ring-inset"

    variants = {
      indigo: "bg-indigo-100 text-indigo-700 ring-indigo-600 dark:bg-indigo-950 dark:text-indigo-400 dark:ring-indigo-600",
      green: "bg-green-100 text-green-700 ring-green-600 dark:bg-green-950 dark:text-green-400 dark:ring-green-600",
      red: "bg-red-100 text-red-700 ring-red-600 dark:bg-red-950 dark:text-red-400 dark:ring-red-600",
      yellow: "bg-yellow-100 text-yellow-700 ring-yellow-600 dark:bg-yellow-950 dark:text-yellow-400 dark:ring-yellow-600"
    }

    variant_classes = variants.fetch(variant, variants[:indigo])

    classes = [ base_classes, variant_classes ].compact.join(" ")
    content_tag(:span, content.titleize, class: classes)
  end

  def dot(color: :green, size: :small, classes: "")
    base_classes = "rounded-full"
    size_classes = {
      small: "w-2 h-2",
      medium: "w-3 h-3",
      large: "w-4 h-4"
    }

    color_classes = {
      green: "bg-green-500",
      red: "bg-red-500",
      yellow: "bg-yellow-500",
      blue: "bg-blue-500",
      purple: "bg-purple-500",
      orange: "bg-orange-500",
      pink: "bg-pink-500"
    }

    size_class = size_classes.fetch(size, size_classes[:small])
    color_class = color_classes.fetch(color, color_classes[:green])

    content_tag(:div, "", class: [ base_classes, size_class, color_class, classes ].compact.join(" "))
  end
end
