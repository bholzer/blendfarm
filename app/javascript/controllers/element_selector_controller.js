import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = ["elementSelector", "elementOption"]
  static values = { targetSelectId: String }

  connect() {
    this.selectElementUsingSelectorTarget();
  }

  selectElementUsingSelectorTarget() {
    if (!this.hasElementOptionTarget || !this.hasElementSelectorTarget) return;

    const selectedValue = this.elementSelectorTarget.value
    this.updateOptions(selectedValue);
  }

  selectElement(event) {
    if (!event.detail || event.detail.sourceId !== this.targetSelectIdValue) {
      return;
    }

    if (!this.hasElementOptionTarget) return

    const selectedValue = event.detail.value;
    this.updateOptions(selectedValue);
  }

  updateOptions(selectedValue) {
    this.elementOptionTargets.forEach(element => {
      if (element.dataset.elementSelectorMatch === selectedValue) {
        element.removeAttribute("hidden")
      } else {
        element.setAttribute("hidden", "true")
      }
    })
  }
}