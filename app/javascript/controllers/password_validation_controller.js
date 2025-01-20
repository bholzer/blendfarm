import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = [
    "password", "passwordConfirmation", "lengthValidation", "letterValidation",
    "numberValidation", "specialCharValidation", "confirmationValidation"
  ]

  // Any of *.!@#$%^&(){}[]:;<>,.?/~_+-=|\
  static specialCharacters = ["*",".","!","@","#","$","%","^","&","(",")","{","}","[","]",":",";","<",">",",",".","?","/","~","_","+","-","=","|","\\"]

  static values = {
    minimumLength: Number
  }

  connect() {}

  getPassword() {
    return this.passwordTarget.value
  }

  hasSpecialCharacter() {
    console.log(this.constructor.specialCharacters)
    console.log(this.getPassword())
    return this.constructor.specialCharacters.some((char) => this.getPassword().includes(char))
  }

  validatePassword() {
    const password = this.getPassword()
    console.log(this.minimumLengthValue)

    const validationTargetMap = [
      [this.lengthValidationTarget, password.length >= this.minimumLengthValue],
      // [this.letterValidationTarget, password.match(/[a-zA-Z]/)],
      // [this.numberValidationTarget, password.match(/[0-9]/)],
      // [this.specialCharValidationTarget, this.hasSpecialCharacter()]
    ]

    validationTargetMap.forEach(([target, isValid]) => {
      if (isValid) {
        target.classList.add("text-green-500")
        target.classList.remove("text-red-500")
      } else {
        target.classList.add("text-red-500")
        target.classList.remove("text-green-500")
      }
    })
  }

  validatePasswordConfirmation() {
    const password = this.getPassword()
    const passwordConfirmation = this.passwordConfirmationTarget.value

    if (password === passwordConfirmation) {
      this.confirmationValidationTarget.classList.add("text-green-500")
      this.confirmationValidationTarget.classList.remove("text-red-500")
    } else {
      this.confirmationValidationTarget.classList.add("text-red-500")
      this.confirmationValidationTarget.classList.remove("text-green-500")
    }
  }
}
