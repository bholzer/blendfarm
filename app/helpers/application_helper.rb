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
end
