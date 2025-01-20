// app/javascript/controllers/form_validation_controller.js
import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = ["requiredField", "submitButton", "errorMessage"]

  connect() {
    // Run an initial check in case fields are pre-filled
    this.toggleSubmitButton()
  }

  preventSubmitIfInvalid(event) {
    if (!this.isFormValid()) {
      event.preventDefault()
      this.showErrors()
    }
  }

  handleInput() {
    this.toggleSubmitButton()
    if (this.isFormValid()) {
      this.clearErrors()
    }
  }

  isFormValid() {
    return this.requiredFieldTargets.every(field => {
      return field.value.trim() !== ""
    })
  }


  toggleSubmitButton() {
    if (this.hasSubmitButtonTarget) {
      if (this.isFormValid()) {
        this.submitButtonTarget.classList.remove("cursor-not-allowed")
      } else {
        console.log("invalid")
        this.submitButtonTarget.classList.add("cursor-not-allowed")
      }
    }
  }

  showErrors() {
    this.requiredFieldTargets.forEach(field => {
      if (field.value.trim() === "") {
        field.classList.add("border-red-500") // for example
      } else {
        field.classList.remove("border-red-500")
      }
    })

    if (this.hasErrorMessageTarget) {
      this.errorMessageTarget.classList.remove("hidden")
    }
  }

  clearErrors() {
    this.requiredFieldTargets.forEach(field => {
      field.classList.remove("border-red-500")
    })

    if (this.hasErrorMessageTarget) {
      this.errorMessageTarget.classList.add("hidden")
    }
  }
}