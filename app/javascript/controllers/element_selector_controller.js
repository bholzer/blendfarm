import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = ["elementSelector", "elementOption"]
  static values = { targetSelectId: String }

  connect() {
    this.selectElementUsingSelectorTarget()
  }

  selectElementUsingSelectorTarget() {
    if (!this.hasElementOptionTarget || !this.hasElementSelectorTarget) return
    const selectedValue = this.elementSelectorTarget.value
    this.updateOptions(selectedValue)
  }

  selectElement(event) {
    if (event.target === this.elementSelectorTarget) {
      this.selectElementUsingSelectorTarget()
    } else if (event.detail) {
      this.updateOptions(event.detail.value)
    } else {
      return
    }
  }

  updateOptions(selectedValue) {
    this.elementOptionTargets.forEach(element => {
      if (element.dataset.elementSelectorMatch.includes(selectedValue)) {
        element.removeAttribute("hidden")
      } else {
        element.setAttribute("hidden", "true")
      }
    })
  }
}