import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = ["elementSelector", "elementOption"]

  connect() {
    this.selectElement()
  }

  selectElement() {
    if (!this.hasElementOptionTarget) return

    const selectedValue = this.elementSelectorTarget.value

    this.elementOptionTargets.forEach(element => {
      if (element.dataset.elementSelectorMatch === selectedValue) {
        element.removeAttribute("hidden")
      } else {
        element.setAttribute("hidden", "true")
      }
    })
  }
}