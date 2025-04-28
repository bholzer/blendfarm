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
    this.dispatch("select", { detail: { value: selectedValue, sourceId: this.element.id } })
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

      const selectedClassToggles = [
        "font-semibold",
        "[&&]:bg-indigo-50",
        "[&&]:dark:bg-neutral-800",
      ]

      selectedClassToggles.forEach(className => {
        optionEl.classList.toggle(className, isSelected);
      })
    });
  }

  // Updates the text displayed in the trigger button
  updateSelectedDisplay() {
    this.selectedDisplayTarget.innerHTML = ''; // Clear previous content

    if (this.selectedValuesValue.length === 0) {
      this.selectedDisplayTarget.textContent = this.multipleValue ? "Select options..." : "Select an option...";
    } else if (this.multipleValue) {
      this.selectedValuesValue.sort().forEach(value => {
        const option = this.optionsValue.find(opt => opt.value === value);
        const text = option ? option.text : value;
        const badgeHTML = `
          <span class="inline-flex items-center gap-x-0.5 rounded-xs bg-gray-100 dark:bg-neutral-700 px-2 py-1 text-sm font-medium text-gray-600 dark:text-neutral-300 mr-1">
            ${text}
            <button type="button"
                    class="group relative -mr-1 h-3.5 w-3.5 rounded-xs hover:bg-gray-500/20 dark:hover:bg-neutral-600"
                    data-action="click->select-component#removeSelection"
                    data-select-component-value-param="${value}">
              <span class="sr-only">Remove</span>
              <svg viewBox="0 0 14 14" class="h-3.5 w-3.5 stroke-gray-600/50 group-hover:stroke-gray-600/75 dark:stroke-neutral-400 dark:group-hover:stroke-neutral-300">
                <path d="M4 4l6 6m0-6l-6 6" />
              </svg>
            </button>
          </span>
        `;
        this.selectedDisplayTarget.insertAdjacentHTML('beforeend', badgeHTML);
      });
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
        groupHeader = `<li class="px-3 py-2 text-sm font-semibold text-gray-500 dark:text-neutral-400 sticky top-0 bg-gray-50 dark:bg-neutral-700 z-10">${option.group}</li>`;
        currentGroup = option.group;
      } else if (!option.group && currentGroup !== null) {
        currentGroup = null;
      }

      const isSelected = this.selectedValuesValue.includes(option.value);
      const optionId = `${this.element.id}-option-${index}`;

      return `
        ${groupHeader}
        <li class="relative cursor-default select-none py-2 pl-3 pr-9 text-gray-900 dark:text-neutral-300 dark:bg-neutral-900 hover:bg-indigo-600 hover:text-white"
            id="${optionId}"
            role="option"
            aria-selected="${isSelected}"
            data-action="click->select-component#select"
            data-select-component-value-param="${option.value}">
          <span class="block truncate">${option.text}</span>
          <span class="absolute inset-y-0 right-0 flex items-center pr-4 text-indigo-600 ${!isSelected ? 'hidden' : ''}" data-select-component-target="checkMark">
            <svg class="h-6 w-6" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clip-rule="evenodd" /></svg>
          </span>
        </li>
      `;
    }).join('');

    this.optionsContainerTarget.innerHTML = optionsHtml;
    this.updateOptionsVisualState();
  }

  removeSelection(event) {
    event.stopPropagation(); // Prevent the dropdown from toggling
    const valueToRemove = event.params.value;
    this.selectedValuesValue = this.selectedValuesValue.filter(v => v !== valueToRemove);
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