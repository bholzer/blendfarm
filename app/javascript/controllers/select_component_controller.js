import { Controller } from "@hotwired/stimulus"

export default class extends Controller {
  static targets = [
    "hiddenSelect",
    "button",
    "dropdown",
    "optionsContainer",
    "selectedDisplay"
    // Optional: "search" for search input
  ]

  static values = {
    multiple: Boolean,
    open: { type: Boolean, default: false },
    options: Array,
    selectedValues: Array
  }

  connect() {
    this.renderOptions();
    this.updateSelectedDisplay();
  }

  disconnect() {}

  toggle(event) {
    event.stopPropagation();
    this.openValue = !this.openValue
  }

  hide(event) {
    if (this.openValue && !this.element.contains(event.target)) {
      this.openValue = false;
    }
  }

  openValueChanged() {
    this.dropdownTarget.classList.toggle("hidden", !this.openValue)
    this.buttonTarget.setAttribute("aria-expanded", this.openValue)
    if (this.openValue) {
      // Optional: Focus first item or search input
      // this.optionsContainerTarget.querySelector('[role="option"]')?.focus();
    }
  }

  select(event) {
    const selectedValue = event.params.value;
    const isSelected = this.selectedValuesValue.includes(selectedValue);
    if (this.multipleValue) {
      if (isSelected) {
        this.selectedValuesValue = this.selectedValuesValue.filter(v => v !== selectedValue);
      } else {
        this.selectedValuesValue = [...this.selectedValuesValue, selectedValue];
      }
    } else {
      this.selectedValuesValue = [selectedValue];
      this.openValue = false;
    }
  }

  selectedValuesValueChanged() {
    this.updateHiddenSelect();
    this.updateOptionsVisualState();
    this.updateSelectedDisplay();
  }

  updateHiddenSelect() {
    const options = this.hiddenSelectTarget.options;
    for (let i = 0; i < options.length; i++) {
      options[i].selected = this.selectedValuesValue.includes(options[i].value);
    }

    // Trigger a change event on the hidden select if needed for other JS integrations
    this.hiddenSelectTarget.dispatchEvent(new Event('change', { bubbles: true }));
  }

  updateOptionsVisualState() {
    this.optionsContainerTarget.querySelectorAll('[role="option"]').forEach(optionEl => {
      const value = optionEl.dataset.selectComponentValueParam;
      const isSelected = this.selectedValuesValue.includes(value);
      optionEl.setAttribute("aria-selected", isSelected);
      const checkMark = optionEl.querySelector('[data-select-component-target="checkMark"]');
      if (checkMark) {
        checkMark.classList.toggle("hidden", !isSelected);
      }

      optionEl.classList.toggle("font-semibold", isSelected && !this.multipleValue); // e.g., bold for single select
      optionEl.classList.toggle("bg-indigo-50", isSelected && this.multipleValue); // e.g., light bg for select-component
    });
  }

  // Updates the text displayed in the trigger button
  updateSelectedDisplay() {
    if (this.selectedValuesValue.length === 0) {
      this.selectedDisplayTarget.textContent = this.multipleValue ? "Select options..." : "Select an option...";
    } else if (this.multipleValue) {
      const selectedTexts = this.selectedValuesValue.map(value => {
        const option = this.optionsValue.find(opt => opt.value === value);
        return option ? option.text : value;
      });
      // Simple example: show count
      this.selectedDisplayTarget.textContent = `${this.selectedValuesValue.length} selected`;
      // More complex: show names, truncated
      // this.selectedDisplayTarget.textContent = selectedTexts.slice(0, 2).join(', ') + (selectedTexts.length > 2 ? ` + ${selectedTexts.length - 2} more` : '');
    } else {
      const selectedOption = this.optionsValue.find(opt => opt.value === this.selectedValuesValue[0]);
      this.selectedDisplayTarget.textContent = selectedOption ? selectedOption.text : this.selectedValuesValue[0];
    }
  }

  renderOptions() {
    let currentGroup = null;
    const optionsHtml = this.optionsValue.map((option, index) => {
      let groupHeader = '';
      if (option.group && option.group !== currentGroup) {
        groupHeader = `<li class="px-3 py-2 text-xs font-semibold text-gray-500 sticky top-0 bg-gray-50 z-10">${option.group}</li>`;
        currentGroup = option.group;
      } else if (!option.group && currentGroup !== null) {
        currentGroup = null;
      }


      const isSelected = this.selectedValuesValue.includes(option.value);
      const optionId = `${this.element.id}-option-${index}`;

      return `
        ${groupHeader}
        <li class="relative cursor-default select-none py-2 pl-3 pr-9 text-gray-900 hover:bg-indigo-600 hover:text-white"
            id="${optionId}"
            role="option"
            aria-selected="${isSelected}"
            data-action="click->select-component#select"
            data-select-component-value-param="${option.value}">
          <span class="block truncate ${isSelected && !this.multipleValue ? 'font-semibold' : ''}">${option.text}</span>
          ${this.multipleValue ? `
            <span class="absolute inset-y-0 right-0 flex items-center pr-4 ${isSelected ? 'text-indigo-600' : 'hidden'}" data-select-component-target="checkMark">
              <svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clip-rule="evenodd" /></svg>
            </span>
          ` : ''}
           ${!this.multipleValue && isSelected ? `
             <span class="absolute inset-y-0 right-0 flex items-center pr-4 text-indigo-600" data-select-component-target="checkMark">
               <svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clip-rule="evenodd" /></svg>
             </span>
           `: ''}
        </li>
      `;
    }).join('');

    this.optionsContainerTarget.innerHTML = optionsHtml;
    this.updateOptionsVisualState();
  }

  // Optional: Implement filter logic if search input is added
  // filter(event) {
  //   const query = event.target.value.toLowerCase();
  //   this.optionsContainerTarget.querySelectorAll('[role="option"]').forEach(optionEl => {
  //     const text = optionEl.textContent.toLowerCase();
  //     optionEl.classList.toggle('hidden', !text.includes(query));
  //   });
  //   // Also hide/show group headers if all their options are hidden
  // }
}