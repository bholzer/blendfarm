import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = [ "hidable" ]

  connect() {
    this.hiddenClass = "hidden"
  }

  toggle(event) {
    event.stopPropagation();
    if (this.hidableTarget.classList.contains(this.hiddenClass)) {
      this.show()
    } else {
      this.hide()
    }
  }

  show() {
    this.hidableTarget.classList.remove(this.hiddenClass)
  }

  hide() {
    if (this.hasHidableTarget && !this.hidableTarget.classList.contains(this.hiddenClass)) {
      this.hidableTarget.classList.add(this.hiddenClass)
    }
  }
} 