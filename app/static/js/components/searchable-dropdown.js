export class SearchableDropdown {
    constructor(root, options = {}) {
        if (!root) throw new Error("SearchableDropdown root is required.");

        this.root = root;
        this.input = root.querySelector("[data-sd-input]");
        this.valueInput = root.querySelector("[data-sd-value]");
        this.panel = root.querySelector("[data-sd-panel]");
        this.toggleButton = root.querySelector("[data-sd-toggle]");
        this.clearButton = root.querySelector("[data-sd-clear]");
        this.emptyMessage = root.querySelector("[data-sd-empty]");

        this.items = [];
        this.filteredItems = [];
        this.activeIndex = -1;
        this.disabled = false;

        this.display = options.display || (item => item.label ?? item.name ?? String(item.id));
        this.value = options.value || (item => item.id);
        this.searchText = options.searchText || (item => this.display(item));
        this.onSelect = options.onSelect || null;
        this.onClear = options.onClear || null;

        this.bindEvents();
    }

    bindEvents() {
        this.input.addEventListener("focus", () => this.open());

        this.input.addEventListener("input", () => {
            this.valueInput.value = "";
            this.filter(this.input.value);
            this.open();
        });

        this.input.addEventListener("keydown", event => {
            if (event.key === "ArrowDown") {
                event.preventDefault();
                this.move(1);
            } else if (event.key === "ArrowUp") {
                event.preventDefault();
                this.move(-1);
            } else if (event.key === "Enter") {
                event.preventDefault();
                const selected = this.filteredItems[this.activeIndex] || this.filteredItems[0];
                if (selected) this.select(selected);
            } else if (event.key === "Escape") {
                this.close();
            }
        });

        this.toggleButton?.addEventListener("click", () => {
            if (this.disabled) return;
            this.isOpen() ? this.close() : this.open();
            this.input.focus();
        });

        this.clearButton?.addEventListener("click", () => {
            this.clearSelection();
            this.input.focus();
        });

        document.addEventListener("click", event => {
            if (!this.root.contains(event.target)) this.close();
        });
    }

    setItems(items) {
        this.items = Array.isArray(items) ? items : [];
        this.filter(this.input.value);
    }

    setDisabled(disabled) {
        this.disabled = Boolean(disabled);
        this.input.disabled = this.disabled;
        if (this.toggleButton) this.toggleButton.disabled = this.disabled;
        this.root.classList.toggle("is-disabled", this.disabled);
        if (this.disabled) this.close();
    }

    setValue(item) {
        if (!item) {
            this.clearSelection();
            return;
        }

        this.input.value = this.display(item);
        this.valueInput.value = String(this.value(item));
        this.render();
    }

    getValue() {
        return this.valueInput.value;
    }

    getSelectedItem() {
        return this.items.find(item =>
            String(this.value(item)) === String(this.valueInput.value)
        ) || null;
    }

    clearSelection({ keepItems = true, silent = false } = {}) {
        this.input.value = "";
        this.valueInput.value = "";
        this.activeIndex = -1;

        if (!keepItems) this.items = [];
        this.filter("");

        if (!silent && this.onClear) this.onClear(this);
    }

    filter(query) {
        const keyword = String(query || "").trim().toLowerCase();

        this.filteredItems = this.items.filter(item =>
            this.searchText(item).toLowerCase().includes(keyword)
        );

        this.activeIndex = this.filteredItems.length ? 0 : -1;
        this.render();
    }

    render() {
        this.panel.innerHTML = "";

        this.filteredItems.forEach((item, index) => {
            const option = document.createElement("button");
            option.type = "button";
            option.className = "sd-option";
            option.textContent = this.display(item);
            option.setAttribute("role", "option");

            option.addEventListener("mouseenter", () => {
                this.activeIndex = index;
                this.refreshActiveOption();
            });

            option.addEventListener("click", () => this.select(item));
            this.panel.appendChild(option);
        });

        this.emptyMessage?.classList.toggle("hidden", this.filteredItems.length > 0);
        this.clearButton?.classList.toggle("hidden", !this.input.value);
        this.refreshActiveOption();
    }

    open() {
        if (this.disabled) return;

        this.root.classList.add("is-open");
        this.panel.hidden = false;
        this.input.setAttribute("aria-expanded", "true");
        this.filter(this.input.value);
    }

    close() {
        this.root.classList.remove("is-open");
        this.panel.hidden = true;
        this.input.setAttribute("aria-expanded", "false");
    }

    isOpen() {
        return this.root.classList.contains("is-open");
    }

    move(direction) {
        if (!this.filteredItems.length) return;

        this.open();

        this.activeIndex =
            (this.activeIndex + direction + this.filteredItems.length) %
            this.filteredItems.length;

        this.refreshActiveOption();
    }

    refreshActiveOption() {
        const options = [...this.panel.querySelectorAll(".sd-option")];

        options.forEach((option, index) => {
            option.classList.toggle("is-active", index === this.activeIndex);
        });

        options[this.activeIndex]?.scrollIntoView({ block: "nearest" });
    }

    async select(item) {
        this.setValue(item);
        this.close();

        this.root.dispatchEvent(new CustomEvent("dropdown:selected", {
            bubbles: true,
            detail: { item }
        }));

        if (this.onSelect) await this.onSelect(item, this);
    }
}
