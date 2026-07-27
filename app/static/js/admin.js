"use strict";

/* ===========================================================
   TENANTCARE ADMIN DASHBOARD
   Uses the existing /api/dashboard/* endpoints
=========================================================== */

const dashboardCharts = {
    category: null,
    priority: null,
    status: null,
    monthly: null,
    technician: null
};

document.addEventListener("DOMContentLoaded", () => {
    initializeSidebar();
    initializeProfileMenu();
    initializeNotifications();
    initializeTableSearch();
    initializeDashboardRefresh();

    loadDashboard();
});

/* ===========================================================
   SIDEBAR
=========================================================== */

function initializeSidebar() {
    const sidebar = document.querySelector(".sidebar");
    const toggleButton = document.getElementById("sidebarToggle");

    if (!sidebar || !toggleButton) {
        return;
    }

    toggleButton.addEventListener("click", () => {
        if (window.innerWidth <= 992) {
            sidebar.classList.toggle("show");
        } else {
            sidebar.classList.toggle("collapsed");
        }
    });

    document.addEventListener("click", event => {
        if (window.innerWidth > 992) {
            return;
        }

        const clickedSidebar = sidebar.contains(event.target);
        const clickedToggle = toggleButton.contains(event.target);

        if (!clickedSidebar && !clickedToggle) {
            sidebar.classList.remove("show");
        }
    });
}

/* ===========================================================
   PROFILE MENU
=========================================================== */

function initializeProfileMenu() {
    const profile = document.querySelector(".profile");

    if (!profile) {
        return;
    }

    const menu = profile.querySelector(".profile-menu");

    if (!menu) {
        return;
    }

    profile.addEventListener("click", event => {
        event.stopPropagation();

        menu.style.display =
            menu.style.display === "block"
                ? "none"
                : "block";
    });

    document.addEventListener("click", () => {
        menu.style.display = "none";
    });
}

/* ===========================================================
   NOTIFICATION PANEL
=========================================================== */

function initializeNotifications() {
    const button = document.getElementById("notificationBtn");
    const panel = document.getElementById("notificationPanel");

    if (!button || !panel) {
        return;
    }

    button.addEventListener("click", event => {
        event.stopPropagation();
        panel.classList.toggle("hidden");
    });

    panel.addEventListener("click", event => {
        event.stopPropagation();
    });

    document.addEventListener("click", () => {
        panel.classList.add("hidden");
    });
}

/* ===========================================================
   TABLE SEARCH
=========================================================== */

function initializeTableSearch() {
    const searchInput = document.getElementById("tableSearch");

    if (!searchInput) {
        return;
    }

    searchInput.addEventListener("input", () => {
        const searchValue = searchInput.value
            .trim()
            .toLowerCase();

        document
            .querySelectorAll("tbody tr")
            .forEach(row => {
                const matches = row.innerText
                    .toLowerCase()
                    .includes(searchValue);

                row.style.display = matches ? "" : "none";
            });
    });
}

/* ===========================================================
   REFRESH BUTTON
=========================================================== */

function initializeDashboardRefresh() {
    const button = document.getElementById(
        "refreshDashboardBtn"
    );

    if (!button) {
        return;
    }

    button.addEventListener("click", async () => {
        button.disabled = true;

        button.innerHTML = `
            <span class="button-spinner"></span>
            Refreshing
        `;

        await loadDashboard();

        button.disabled = false;

        button.innerHTML = `
            <i class="bi bi-arrow-clockwise"></i>
            Refresh
        `;
    });
}

/* ===========================================================
   DASHBOARD LOADER
=========================================================== */

async function loadDashboard() {
    setDashboardLoading(true);

    try {
        const currentYear = new Date().getFullYear();

        const [
            summary,
            statusResponse,
            priorityResponse,
            categoryResponse,
            buildingResponse,
            monthlyResponse,
            technicianResponse,
            vendorResponse
        ] = await Promise.all([
            fetchDashboardData("/api/dashboard/summary"),

            fetchDashboardData(
                "/api/dashboard/incidents-by-status"
            ),

            fetchDashboardData(
                "/api/dashboard/incidents-by-priority"
            ),

            fetchDashboardData(
                "/api/dashboard/incidents-by-category"
            ),

            fetchDashboardData(
                "/api/dashboard/incidents-by-building"
            ),

            fetchDashboardData(
                `/api/dashboard/monthly-trend?year=${currentYear}`
            ),

            fetchDashboardData(
                "/api/dashboard/technician-performance?limit=10"
            ),

            fetchDashboardData(
                "/api/dashboard/vendor-performance?limit=10"
            )
        ]);

        renderDashboardSummary(summary);

        renderCategoryChart(
            categoryResponse.items || []
        );

        renderPriorityChart(
            priorityResponse.items || []
        );

        renderStatusChart(
            statusResponse.items || []
        );

        renderMonthlyTrendChart(
            monthlyResponse.items || []
        );

        renderTechnicianPerformance(
            technicianResponse.items || []
        );

        renderVendorPerformance(
            vendorResponse.items || []
        );

        renderBuildingLeaderboard(
            buildingResponse.items || []
        );

        showToast(
            "Dashboard updated successfully.",
            "success"
        );
    } catch (error) {
        console.error("Dashboard loading failed:", error);

        showToast(
            "Unable to load dashboard information.",
            "danger"
        );
    } finally {
        setDashboardLoading(false);
    }
}

async function fetchDashboardData(url) {
    const response = await fetch(url, {
        method: "GET",
        headers: {
            Accept: "application/json"
        }
    });

    if (!response.ok) {
        let errorMessage =
            `Request failed with status ${response.status}`;

        try {
            const errorBody = await response.json();

            errorMessage =
                errorBody.detail || errorMessage;
        } catch {
            // Response did not contain JSON.
        }

        throw new Error(errorMessage);
    }

    return response.json();
}

/* ===========================================================
   SUMMARY CARDS
=========================================================== */

function renderDashboardSummary(summary) {
    const incidents = summary.incidents || {};
    const priorities = summary.priorities || {};
    const technicians = summary.technicians || {};
    const vendors = summary.vendors || {};
    const properties = summary.properties || {};
    const sla = summary.sla || {};

    const openIncidents =
        numberValue(incidents.new) +
        numberValue(incidents.awaiting_assignment) +
        numberValue(incidents.assigned) +
        numberValue(incidents.accepted) +
        numberValue(incidents.traveling) +
        numberValue(incidents.arrived) +
        numberValue(incidents.in_progress) +
        numberValue(incidents.paused) +
        numberValue(incidents.work_completed) +
        numberValue(incidents.pending_approval) +
        numberValue(incidents.reopened);

    const pendingAcceptance =
        numberValue(incidents.assigned);

    const reportPending =
        numberValue(incidents.work_completed) +
        numberValue(incidents.pending_approval);

    animateElement(
        "totalIncidents",
        incidents.total_incidents
    );

    animateElement(
        "openIncidents",
        openIncidents
    );

    animateElement(
        "pendingAcceptance",
        pendingAcceptance
    );

    animateElement(
        "inProgress",
        incidents.in_progress
    );

    animateElement(
        "reportPending",
        reportPending
    );

    animateElement(
        "resolvedIncidents",
        incidents.resolved
    );

    animateElement(
        "closedIncidents",
        incidents.closed
    );

    animateElement(
        "slaBreached",
        sla.breached
    );

    setText(
        "newIncidentCount",
        incidents.new
    );

    setText(
        "awaitingAssignmentCount",
        incidents.awaiting_assignment
    );

    setText(
        "assignedIncidentCount",
        incidents.assigned
    );

    setText(
        "acceptedIncidentCount",
        incidents.accepted
    );

    setText(
        "travelingIncidentCount",
        incidents.traveling
    );

    setText(
        "arrivedIncidentCount",
        incidents.arrived
    );

    setText(
        "pausedIncidentCount",
        incidents.paused
    );

    setText(
        "completedIncidentCount",
        incidents.work_completed
    );

    setText(
        "pendingApprovalCount",
        incidents.pending_approval
    );

    setText(
        "reopenedIncidentCount",
        incidents.reopened
    );

    setText(
        "emergencyPriorityCount",
        priorities.emergency
    );

    setText(
        "highPriorityCount",
        priorities.high
    );

    setText(
        "mediumPriorityCount",
        priorities.medium
    );

    setText(
        "lowPriorityCount",
        priorities.low
    );

    setText(
        "totalTechnicians",
        technicians.total_technicians
    );

    setText(
        "availableTechnicians",
        technicians.available
    );

    setText(
        "busyTechnicians",
        technicians.busy
    );

    setText(
        "inactiveTechnicians",
        technicians.inactive
    );

    setText(
        "onLeaveTechnicians",
        technicians.on_leave
    );

    setText(
        "totalVendors",
        vendors.total_vendors
    );

    setText(
        "activeVendors",
        vendors.active_vendors
    );

    setText(
        "inactiveVendors",
        vendors.inactive_vendors
    );

    setText(
        "totalBuildings",
        properties.total_buildings
    );

    setText(
        "activeBuildings",
        properties.active_buildings
    );

    setText(
        "totalUnits",
        properties.total_units
    );

    setText(
        "occupiedUnits",
        properties.occupied_units
    );

    setText(
        "vacantUnits",
        properties.vacant_units
    );

    setText(
        "maintenanceUnits",
        properties.maintenance_units
    );

    renderSlaSummary(sla);
}

function animateElement(elementId, value) {
    const element = document.getElementById(elementId);

    if (!element) {
        return;
    }

    animateCounter(
        element,
        numberValue(value)
    );
}

function animateCounter(element, target) {
    const startValue =
        Number(
            element.textContent.replace(/,/g, "")
        ) || 0;

    const difference = target - startValue;
    const duration = 650;
    const startTime = performance.now();

    function update(currentTime) {
        const elapsed = currentTime - startTime;

        const progress = Math.min(
            elapsed / duration,
            1
        );

        const easedProgress =
            1 - Math.pow(1 - progress, 3);

        const currentValue = Math.round(
            startValue +
            difference * easedProgress
        );

        element.textContent =
            currentValue.toLocaleString("en-IN");

        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }

    requestAnimationFrame(update);
}

/* ===========================================================
   CATEGORY CHART
=========================================================== */

function renderCategoryChart(items) {
    const canvas = document.getElementById(
        "categoryChart"
    );

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    destroyChart("category");

    const sortedItems = [...items]
        .sort((first, second) => {
            return second.value - first.value;
        });

    const labels = sortedItems.map(item => item.label);
    const values = sortedItems.map(item => item.value);

    dashboardCharts.category = new Chart(canvas, {
        type: "bar",

        data: {
            labels,
            datasets: [
                {
                    label: "Incidents",
                    data: values,
                    backgroundColor:
                        "rgba(34, 197, 94, 0.75)",
                    borderColor: "#22c55e",
                    borderWidth: 1,
                    borderRadius: 8,
                    maxBarThickness: 36
                }
            ]
        },

        options: {
            indexAxis: "y",
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                },

                tooltip: {
                    callbacks: {
                        label(context) {
                            return `${context.raw} incident${
                                context.raw === 1 ? "" : "s"
                            }`;
                        }
                    }
                }
            },

            scales: {
                x: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0,
                        color: getChartTextColor()
                    },

                    grid: {
                        color: getChartGridColor()
                    }
                },

                y: {
                    ticks: {
                        color: getChartTextColor()
                    },

                    grid: {
                        display: false
                    }
                }
            }
        }
    });
}

/* ===========================================================
   PRIORITY CHART
=========================================================== */

function renderPriorityChart(items) {
    const canvas = document.getElementById(
        "priorityChart"
    );

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    destroyChart("priority");

    const labels = items.map(item => item.label);
    const values = items.map(item => item.value);

    dashboardCharts.priority = new Chart(canvas, {
        type: "doughnut",

        data: {
            labels,

            datasets: [
                {
                    data: values,

                    backgroundColor: labels.map(
                        getPriorityColor
                    ),

                    borderColor: "#172033",
                    borderWidth: 4,
                    hoverOffset: 8
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "65%",

            plugins: {
                legend: {
                    position: "bottom",

                    labels: {
                        color: getChartTextColor(),
                        usePointStyle: true,
                        padding: 18
                    }
                }
            }
        }
    });
}

/* ===========================================================
   STATUS CHART
=========================================================== */

function renderStatusChart(items) {
    const canvas = document.getElementById(
        "statusChart"
    );

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    destroyChart("status");

    const filteredItems = items.filter(
        item => numberValue(item.value) > 0
    );

    dashboardCharts.status = new Chart(canvas, {
        type: "bar",

        data: {
            labels: filteredItems.map(
                item => item.label
            ),

            datasets: [
                {
                    label: "Incidents",
                    data: filteredItems.map(
                        item => item.value
                    ),

                    backgroundColor:
                        "rgba(59, 130, 246, 0.72)",

                    borderColor: "#3b82f6",
                    borderWidth: 1,
                    borderRadius: 8
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    display: false
                }
            },

            scales: {
                x: {
                    ticks: {
                        color: getChartTextColor(),
                        maxRotation: 45,
                        minRotation: 0
                    },

                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0,
                        color: getChartTextColor()
                    },

                    grid: {
                        color: getChartGridColor()
                    }
                }
            }
        }
    });
}

/* ===========================================================
   MONTHLY TREND
=========================================================== */

function renderMonthlyTrendChart(items) {
    const canvas = document.getElementById(
        "monthlyTrendChart"
    );

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    destroyChart("monthly");

    dashboardCharts.monthly = new Chart(canvas, {
        type: "line",

        data: {
            labels: items.map(
                item => item.month.substring(0, 3)
            ),

            datasets: [
                {
                    label: "Created",
                    data: items.map(
                        item => item.created
                    ),

                    borderColor: "#3b82f6",
                    backgroundColor:
                        "rgba(59, 130, 246, 0.12)",

                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 7,
                    tension: 0.35,
                    fill: true
                },

                {
                    label: "Resolved",
                    data: items.map(
                        item => item.resolved
                    ),

                    borderColor: "#22c55e",
                    backgroundColor:
                        "rgba(34, 197, 94, 0.08)",

                    borderWidth: 3,
                    pointRadius: 4,
                    pointHoverRadius: 7,
                    tension: 0.35,
                    fill: true
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            interaction: {
                mode: "index",
                intersect: false
            },

            plugins: {
                legend: {
                    labels: {
                        color: getChartTextColor(),
                        usePointStyle: true
                    }
                }
            },

            scales: {
                x: {
                    ticks: {
                        color: getChartTextColor()
                    },

                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0,
                        color: getChartTextColor()
                    },

                    grid: {
                        color: getChartGridColor()
                    }
                }
            }
        }
    });
}

/* ===========================================================
   TECHNICIAN PERFORMANCE
=========================================================== */

function renderTechnicianPerformance(items) {
    renderTechnicianChart(items);
    renderTechnicianTable(items);
}

function renderTechnicianChart(items) {
    const canvas = document.getElementById(
        "technicianWorkloadChart"
    );

    if (!canvas || typeof Chart === "undefined") {
        return;
    }

    destroyChart("technician");

    dashboardCharts.technician = new Chart(canvas, {
        type: "bar",

        data: {
            labels: items.map(
                item => item.technician_name
            ),

            datasets: [
                {
                    label: "Total Assignments",
                    data: items.map(
                        item => item.total_assignments
                    ),

                    backgroundColor:
                        "rgba(59, 130, 246, 0.72)",

                    borderColor: "#3b82f6",
                    borderWidth: 1,
                    borderRadius: 8
                },

                {
                    label: "Completed",
                    data: items.map(
                        item => item.completed_assignments
                    ),

                    backgroundColor:
                        "rgba(34, 197, 94, 0.72)",

                    borderColor: "#22c55e",
                    borderWidth: 1,
                    borderRadius: 8
                }
            ]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    labels: {
                        color: getChartTextColor(),
                        usePointStyle: true
                    }
                }
            },

            scales: {
                x: {
                    ticks: {
                        color: getChartTextColor()
                    },

                    grid: {
                        display: false
                    }
                },

                y: {
                    beginAtZero: true,

                    ticks: {
                        precision: 0,
                        color: getChartTextColor()
                    },

                    grid: {
                        color: getChartGridColor()
                    }
                }
            }
        }
    });
}

function renderTechnicianTable(items) {
    const container = document.getElementById(
        "technicianPerformanceList"
    );

    if (!container) {
        return;
    }

    if (!items.length) {
        container.innerHTML = `
            <div class="dashboard-empty-state">
                No technician performance data available.
            </div>
        `;

        return;
    }

    container.innerHTML = items
        .map(item => {
            const completionRate =
                calculatePercentage(
                    item.completed_assignments,
                    item.total_assignments
                );

            return `
                <div class="performance-list-item">

                    <div class="performance-list-main">

                        <div>
                            <strong>
                                ${escapeHtml(
                                    item.technician_name
                                )}
                            </strong>

                            <small>
                                ${item.total_assignments}
                                assignment(s)
                            </small>
                        </div>

                        <span>
                            ${completionRate}%
                        </span>

                    </div>

                    <div class="performance-track">
                        <div
                            class="performance-fill"
                            style="width: ${completionRate}%"
                        ></div>
                    </div>

                    <div class="performance-metrics">
                        <span>
                            Accepted:
                            ${item.accepted_assignments}
                        </span>

                        <span>
                            Declined:
                            ${item.declined_assignments}
                        </span>

                        <span>
                            Completed:
                            ${item.completed_assignments}
                        </span>

                        <span>
                            Resolved:
                            ${item.resolved_incidents}
                        </span>
                    </div>

                </div>
            `;
        })
        .join("");
}

/* ===========================================================
   VENDOR PERFORMANCE
=========================================================== */

function renderVendorPerformance(items) {
    const container = document.getElementById(
        "vendorPerformanceList"
    );

    if (!container) {
        return;
    }

    if (!items.length) {
        container.innerHTML = `
            <div class="dashboard-empty-state">
                No vendor performance data available.
            </div>
        `;

        return;
    }

    container.innerHTML = items
        .map(item => {
            const completionRate =
                calculatePercentage(
                    item.completed_assignments,
                    item.total_assignments
                );

            return `
                <div class="performance-list-item">

                    <div class="performance-list-main">

                        <div>
                            <strong>
                                ${escapeHtml(
                                    item.vendor_name
                                )}
                            </strong>

                            <small>
                                ${item.total_technicians}
                                technician(s)
                            </small>
                        </div>

                        <span>
                            ${completionRate}%
                        </span>

                    </div>

                    <div class="performance-track">
                        <div
                            class="performance-fill"
                            style="width: ${completionRate}%"
                        ></div>
                    </div>

                    <div class="performance-metrics">

                        <span>
                            Assignments:
                            ${item.total_assignments}
                        </span>

                        <span>
                            Completed:
                            ${item.completed_assignments}
                        </span>

                        <span>
                            Resolved:
                            ${item.resolved_incidents}
                        </span>

                    </div>

                </div>
            `;
        })
        .join("");
}

/* ===========================================================
   BUILDING LEADERBOARD
=========================================================== */

function renderBuildingLeaderboard(items) {
    const container = document.getElementById(
        "buildingIncidentList"
    );

    if (!container) {
        return;
    }

    if (!items.length) {
        container.innerHTML = `
            <div class="dashboard-empty-state">
                No building incident data available.
            </div>
        `;

        return;
    }

    const maximumValue = Math.max(
        ...items.map(item => numberValue(item.value)),
        1
    );

    container.innerHTML = items
        .slice(0, 10)
        .map(item => {
            const width =
                Math.round(
                    numberValue(item.value) /
                    maximumValue *
                    100
                );

            return `
                <div class="building-incident-item">

                    <div class="building-incident-header">
                        <span>
                            ${escapeHtml(item.label)}
                        </span>

                        <strong>
                            ${item.value}
                        </strong>
                    </div>

                    <div class="performance-track">
                        <div
                            class="building-progress-fill"
                            style="width: ${width}%"
                        ></div>
                    </div>

                </div>
            `;
        })
        .join("");
}

/* ===========================================================
   SLA SUMMARY
=========================================================== */

function renderSlaSummary(sla) {
    setText(
        "totalSlaRecords",
        sla.total_sla_records
    );

    setText(
        "runningSlaCount",
        sla.running
    );

    setText(
        "warningSlaCount",
        sla.warning
    );

    setText(
        "withinSlaCount",
        sla.within_sla
    );

    setText(
        "breachedSlaCount",
        sla.breached
    );

    setText(
        "responseBreachedCount",
        sla.response_breached
    );

    setText(
        "resolutionBreachedCount",
        sla.resolution_breached
    );

    const total = numberValue(
        sla.total_sla_records
    );

    const withinPercentage =
        calculatePercentage(
            sla.within_sla,
            total
        );

    const warningPercentage =
        calculatePercentage(
            sla.warning,
            total
        );

    const breachedPercentage =
        calculatePercentage(
            sla.breached,
            total
        );

    setText(
        "withinSlaPercentage",
        `${withinPercentage}%`
    );

    setText(
        "warningSlaPercentage",
        `${warningPercentage}%`
    );

    setText(
        "breachedSlaPercentage",
        `${breachedPercentage}%`
    );

    setProgressWidth(
        "withinSlaProgress",
        withinPercentage
    );

    setProgressWidth(
        "warningSlaProgress",
        warningPercentage
    );

    setProgressWidth(
        "breachedSlaProgress",
        breachedPercentage
    );
}

/* ===========================================================
   HELPERS
=========================================================== */

function getChartTextColor() {
    return "#cbd5e1";
}

function getChartGridColor() {
    return "rgba(148, 163, 184, 0.12)";
}

function destroyChart(chartName) {
    if (dashboardCharts[chartName]) {
        dashboardCharts[chartName].destroy();
        dashboardCharts[chartName] = null;
    }
}

function getPriorityColor(priority) {
    const value = String(priority).toLowerCase();

    if (value === "emergency") {
        return "#dc2626";
    }

    if (value === "high") {
        return "#f97316";
    }

    if (value === "medium") {
        return "#f59e0b";
    }

    if (value === "low") {
        return "#3b82f6";
    }

    return "#8b5cf6";
}

function calculatePercentage(value, total) {
    const safeValue = numberValue(value);
    const safeTotal = numberValue(total);

    if (safeTotal <= 0) {
        return 0;
    }

    return Math.min(
        100,
        Math.round(
            safeValue / safeTotal * 100
        )
    );
}

function numberValue(value) {
    const number = Number(value);

    return Number.isFinite(number)
        ? number
        : 0;
}

function setText(elementId, value) {
    const element = document.getElementById(elementId);

    if (!element) {
        return;
    }

    element.textContent =
        value === null || value === undefined
            ? "0"
            : String(value);
}

function setProgressWidth(elementId, percentage) {
    const element = document.getElementById(elementId);

    if (!element) {
        return;
    }

    element.style.width = `${percentage}%`;
}

function setDashboardLoading(isLoading) {
    document.body.classList.toggle(
        "dashboard-loading",
        isLoading
    );
}

function escapeHtml(value) {
    const element = document.createElement("div");

    element.textContent =
        value === null || value === undefined
            ? ""
            : String(value);

    return element.innerHTML;
}

/* ===========================================================
   TOAST
=========================================================== */

function showToast(message, type = "success") {
    const container =
        document.getElementById("toastContainer") ||
        document.body;

    const toast = document.createElement("div");

    toast.className =
        `admin-toast admin-toast-${type}`;

    toast.innerHTML = `
        <i class="bi ${
            type === "danger"
                ? "bi-exclamation-circle"
                : "bi-check-circle"
        }"></i>

        <span>${escapeHtml(message)}</span>
    `;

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

/* ===========================================================
   RESIZE
=========================================================== */

window.addEventListener("resize", () => {
    if (window.innerWidth > 992) {
        const sidebar =
            document.querySelector(".sidebar");

        if (sidebar) {
            sidebar.classList.remove("show");
        }
    }
});