/*
===========================================
 TenantCare Enterprise - Global Base JS
===========================================
*/

document.addEventListener("DOMContentLoaded", () => {
    hideLoader();
    initSidebarToggle();
    initActiveNavigation();
    initRippleButtons();
});

/* ===========================
   Loader
=========================== */

function hideLoader() {
    const loader = document.getElementById("loader");

    if (!loader) return;

    setTimeout(() => {
        loader.style.opacity = "0";
        loader.style.pointerEvents = "none";

        setTimeout(() => {
            loader.style.display = "none";
        }, 400);

    }, 700);
}

/* ===========================
   Sidebar
=========================== */

function initSidebarToggle() {

    const toggle = document.getElementById("sidebarToggle");
    const sidebar = document.querySelector(".sidebar");

    if (!toggle || !sidebar) return;

    toggle.addEventListener("click", () => {
        sidebar.classList.toggle("collapsed");
    });

}

/* ===========================
   Active Menu
=========================== */

function initActiveNavigation() {

    const links = document.querySelectorAll(".sidebar a");

    links.forEach(link => {

        link.addEventListener("click", () => {

            links.forEach(item => {
                item.classList.remove("active");
            });

            link.classList.add("active");

        });

    });

}

/* ===========================
   Toast Notification
=========================== */

function showToast(message, type = "success") {

    let container = document.getElementById("toastContainer");

    if (!container) {

        container = document.createElement("div");
        container.id = "toastContainer";

        document.body.appendChild(container);

    }

    const toast = document.createElement("div");

    toast.className = `toast toast-${type}`;
    toast.innerHTML = message;

    container.appendChild(toast);

    requestAnimationFrame(() => {
        toast.classList.add("show");
    });

    setTimeout(() => {

        toast.classList.remove("show");

        setTimeout(() => {
            toast.remove();
        }, 300);

    }, 3000);

}

/* ===========================
   Modal
=========================== */

function openModal(content) {

    const modal = document.getElementById("modalContainer");

    if (!modal) return;

    modal.innerHTML = `
        <div class="modal-overlay">

            <div class="modal-window">

                <button class="modal-close">&times;</button>

                ${content}

            </div>

        </div>
    `;

    modal
        .querySelector(".modal-close")
        .addEventListener("click", closeModal);

    modal
        .querySelector(".modal-overlay")
        .addEventListener("click", function (e) {

            if (e.target.classList.contains("modal-overlay")) {

                closeModal();

            }

        });

}

function closeModal() {

    const modal = document.getElementById("modalContainer");

    if (modal) {

        modal.innerHTML = "";

    }

}

/* ===========================
   Ripple Effect
=========================== */

function initRippleButtons() {

    document
        .querySelectorAll(".btn, .icon-btn")
        .forEach(button => {

            button.addEventListener("click", function (e) {

                const ripple = document.createElement("span");

                ripple.className = "ripple";

                const rect = this.getBoundingClientRect();

                ripple.style.left = (e.clientX - rect.left) + "px";
                ripple.style.top = (e.clientY - rect.top) + "px";

                this.appendChild(ripple);

                setTimeout(() => {
                    ripple.remove();
                }, 600);

            });

        });

}

/* ===========================
   Counter Animation
=========================== */

function animateCounter(element, target) {

    let value = 0;

    const step = Math.max(
        1,
        Math.ceil(target / 60)
    );

    const timer = setInterval(() => {

        value += step;

        if (value >= target) {

            value = target;

            clearInterval(timer);

        }

        element.textContent = value;

    }, 16);

}

/* ===========================
   Utility Functions
=========================== */

function formatDate(date) {

    return new Date(date)
        .toLocaleDateString();

}

function formatTime(date) {

    return new Date(date)
        .toLocaleTimeString([], {

            hour: "2-digit",
            minute: "2-digit"

        });

}

/* ===========================
   Coming Soon
=========================== */

// Dashboard Charts
// Notification Dropdown
// Theme Switcher
// Global Search
// Smart Tables
// Calendar
// Live Dashboard Refresh
// WebSocket Notifications