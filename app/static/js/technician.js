document.addEventListener("DOMContentLoaded", () => {
    initTechnicianSidebar();
    initTechnicianSearch();
    initTechnicianCounters();
    initPasswordToggle();
    initAssignmentActions();
    initTechnicianModals();
    initProfileForm();
});

function initTechnicianSidebar() {

    const sidebar = document.querySelector(".tech-sidebar");
    const toggle = document.getElementById("techSidebarToggle");

    if (!sidebar || !toggle) return;

    toggle.addEventListener("click", () => {

        if (window.innerWidth <= 860) {
            sidebar.classList.toggle("mobile-open");
        } else {
            sidebar.classList.toggle("collapsed");
        }

    });

}

function initTechnicianSearch() {

    const search = document.getElementById("techTableSearch");

    if (!search) return;

    search.addEventListener("input", () => {

        const value = search.value.toLowerCase();

        document.querySelectorAll("[data-search-row]").forEach(row => {

            row.style.display =
                row.innerText.toLowerCase().includes(value)
                ? ""
                : "none";

        });

    });

}

function initTechnicianCounters() {

    document.querySelectorAll("[data-tech-counter]").forEach(counter => {

        const target = parseInt(counter.dataset.techCounter);

        let current = 0;

        const increment = Math.ceil(target / 50);

        const timer = setInterval(() => {

            current += increment;

            if (current >= target) {

                current = target;

                clearInterval(timer);

            }

            counter.innerText = current;

        }, 20);

    });

}

function initPasswordToggle() {

    const checkbox = document.getElementById("toggleTechnicianPassword");
    const password = document.getElementById("technicianPassword");

    if (!checkbox || !password) return;

    checkbox.addEventListener("change", () => {

        password.type =
            checkbox.checked
            ? "text"
            : "password";

    });

}

function initAssignmentActions() {

    document.querySelectorAll("[data-tech-action]").forEach(button => {

        button.addEventListener("click", () => {

            const action = button.dataset.techAction;

            alert("Status Updated : " + action);

        });

    });

}

function initTechnicianModals() {

    document.querySelectorAll("[data-open-tech-modal]").forEach(button => {

        button.addEventListener("click", () => {

            const modal =
                document.getElementById(button.dataset.openTechModal);

            if (modal)
                modal.classList.add("open");

        });

    });

    document.querySelectorAll("[data-close-tech-modal]").forEach(button => {

        button.addEventListener("click", () => {

            button.closest(".tech-modal")
                  .classList.remove("open");

        });

    });

}

function initProfileForm() {

    const form =
        document.getElementById("technicianProfileForm");

    if (!form) return;

    form.addEventListener("submit", function(e){

        e.preventDefault();

        alert("Profile Updated Successfully");

    });

}