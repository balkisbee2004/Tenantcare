"use strict";

const API = {
    incidents: "/api/incidents",
    summary: "/api/dashboard/summary",
    buildings: "/api/buildings",
    categories: "/api/incident-categories",
    types: "/api/incident-types",
    tenants: "/api/tenants",
    units: "/api/units",
    technicians: "/api/technicians"
};

const state = {
    page: 1,
    pageSize: 20,
    total: 0,
    search: "",
    filters: { building_id: "", category_id: "", incident_status: "", priority: "", technician_id: "" },
    items: [],
    selected: new Set(),
    masters: { buildings: [], categories: [], types: [], tenants: [], units: [], technicians: [] },
    activeIncident: null,
    editMode: false,
    dropdowns: new Map(),
    wizardStep: 1
};

document.addEventListener("DOMContentLoaded", async () => {
    bindBaseEvents();
    initializeDropdowns();
    initializeWizard();
    await Promise.allSettled([loadMasters(), loadSummary()]);
    await loadIncidents();
});

function bindBaseEvents() {
    const search = byId("incidentSearch");
    let timer;

    search?.addEventListener("input", () => {
        byId("clearIncidentSearch")?.classList.toggle("hidden", !search.value);
        clearTimeout(timer);
        timer = setTimeout(() => {
            state.search = search.value.trim();
            state.page = 1;
            loadIncidents();
        }, 350);
    });

    byId("clearIncidentSearch")?.addEventListener("click", () => {
        search.value = "";
        state.search = "";
        state.page = 1;
        byId("clearIncidentSearch").classList.add("hidden");
        loadIncidents();
    });

    byId("applyIncidentFilters")?.addEventListener("click", applyFilters);
    byId("resetIncidentFilters")?.addEventListener("click", resetFilters);
    byId("refreshIncidents")?.addEventListener("click", refreshAll);
    byId("incidentPageSize")?.addEventListener("change", event => {
        state.pageSize = Number(event.target.value) || 20;
        state.page = 1;
        loadIncidents();
    });

    byId("firstIncidentPage")?.addEventListener("click", () => goToPage(1));
    byId("previousIncidentPage")?.addEventListener("click", () => goToPage(state.page - 1));
    byId("nextIncidentPage")?.addEventListener("click", () => goToPage(state.page + 1));
    byId("lastIncidentPage")?.addEventListener("click", () => goToPage(totalPages()));

    byId("selectAllIncidents")?.addEventListener("change", event => {
        state.items.forEach(item => event.target.checked ? state.selected.add(item.id) : state.selected.delete(item.id));
        renderIncidentRows();
        updateSelectionBar();
    });

    byId("clearIncidentSelection")?.addEventListener("click", clearSelection);
    byId("bulkExportIncidents")?.addEventListener("click", () => exportCsv(selectedItems()));

    byId("exportMenuButton")?.addEventListener("click", event => {
        event.stopPropagation();
        byId("exportMenu")?.classList.toggle("hidden");
    });

    document.querySelectorAll("[data-export]").forEach(button => {
        button.addEventListener("click", () => {
            const mode = button.dataset.export;
            byId("exportMenu")?.classList.add("hidden");
            mode === "print" ? window.print() : exportCsv(state.items);
        });
    });

    document.addEventListener("click", () => {
        byId("exportMenu")?.classList.add("hidden");
        document.querySelector(".row-action-menu")?.remove();
    });

    byId("toggleIncidentFilters")?.addEventListener("click", () => {
        const body = byId("incidentFilterBody");
        const collapsed = body.classList.toggle("hidden");
        const button = byId("toggleIncidentFilters");
        button.querySelector("span").textContent = collapsed ? "Expand" : "Collapse";
        button.querySelector("i").className = collapsed ? "bi bi-chevron-down" : "bi bi-chevron-up";
    });

    byId("closeIncidentDrawer")?.addEventListener("click", closeDrawer);
    byId("incidentDrawerOverlay")?.addEventListener("click", closeDrawer);
    byId("editIncidentDrawer")
    ?.addEventListener("click", startIncidentEdit);

    byId("cancelIncidentEdit")
        ?.addEventListener("click", cancelIncidentEdit);

    byId("saveIncidentDrawer")
        ?.addEventListener("click", saveIncidentChanges);

    document
        .querySelectorAll("[data-drawer-tab]")
        .forEach(button => {
            button.addEventListener("click", () => {
                activateDrawerTab(
                    button.dataset.drawerTab
                );
            });
        });
    document.querySelectorAll("[data-drawer-tab]").forEach(button => {
        button.addEventListener("click", () => {
        activateDrawerTab(button.dataset.drawerTab);
    });
});

document.addEventListener("keydown", event => {
    if (
        event.key === "Escape" &&
        byId("incidentDrawer")?.classList.contains("open")
    ) {
        closeDrawer();
    }
});
}

async function refreshAll() {
    const button = byId("refreshIncidents");
    setButtonLoading(button, true, "Refreshing");
    try {
        await Promise.all([loadSummary(), loadIncidents()]);
        showToast("Incident data refreshed.", "success");
    } finally {
        setButtonLoading(button, false);
    }
}

async function loadSummary() {
    try {
        const summary = await fetchJson(API.summary);
        const incidents = summary.incidents || {};
        const sla = summary.sla || {};
        const open = [
            "new","awaiting_assignment","assigned","accepted","traveling","arrived",
            "in_progress","paused","work_completed","pending_approval","reopened"
        ].reduce((sum, key) => sum + num(incidents[key]), 0);

        setCounter("kpiTotalIncidents", incidents.total_incidents);
        setCounter("kpiOpenIncidents", open);
        setCounter("kpiInProgressIncidents", incidents.in_progress);
        setCounter("kpiResolvedIncidents", incidents.resolved);
        setCounter("kpiEmergencyIncidents", summary.priorities?.emergency);
        setCounter("kpiSlaBreached", sla.breached);
    } catch (error) {
        console.warn("Summary endpoint unavailable:", error);
    }
}

async function loadIncidents() {
    renderLoadingRows();
    const skip = (state.page - 1) * state.pageSize;
    const params = new URLSearchParams({ skip: String(skip), limit: String(state.pageSize) });

    if (state.search) params.set("search", state.search);
    Object.entries(state.filters).forEach(([key, value]) => value && params.set(key, value));

    try {
        const payload = await fetchJson(`${API.incidents}?${params}`);
        console.log("Incident API response:", payload);
        const normalized = normalizeListResponse(payload);
        state.items = normalized.items;
        state.total = normalized.total;
        removeMissingSelections();
        renderIncidentRows();
        renderPagination();
        updateSelectionBar();
        byId("incidentLastUpdated").textContent = new Intl.DateTimeFormat("en-IN", {
            dateStyle: "medium", timeStyle: "short"
        }).format(new Date());
    } catch (error) {
        state.items = [];
        state.total = 0;
        byId("incidentTableBody").innerHTML = `
            <tr><td colspan="10"><div class="dashboard-empty-state">
                <strong>Unable to load incidents</strong><br>${escapeHtml(error.message)}
            </div></td></tr>`;
        renderPagination();
        showToast(error.message, "danger");
    }
}

function normalizeListResponse(payload) {
    if (Array.isArray(payload)) {
        return {
            items: payload,
            total: payload.length
        };
    }

    if (!payload || typeof payload !== "object") {
        return {
            items: [],
            total: 0
        };
    }

    const possibleArrays = [
        payload.items,
        payload.incidents,
        payload.results,
        payload.data,
        payload.records,
        payload.buildings,
        payload.units,
        payload.tenants,
        payload.categories,
        payload.incident_categories,
        payload.incident_types,
        payload.types,
        payload.vendors,
        payload.technicians
    ];

    const items =
        possibleArrays.find(value => Array.isArray(value)) || [];

    const total = num(
        payload.total ??
        payload.count ??
        payload.total_items ??
        payload.total_records ??
        items.length
    );

    return {
        items,
        total
    };
}

function renderLoadingRows() {
    byId("incidentTableBody").innerHTML = Array.from({length: 7}, () => `
        <tr>${Array.from({length:10}, () => '<td><div class="table-skeleton"></div></td>').join("")}</tr>
    `).join("");
}

function renderIncidentRows() {
    const body = byId("incidentTableBody");

    if (!body) {
        return;
    }

    if (!state.items.length) {
        body.innerHTML = `
            <tr>
                <td colspan="10">
                    <div class="dashboard-empty-state">
                        <i class="bi bi-inbox"></i>
                        <strong>No incidents found</strong>
                        <span>Change the filters or create a new incident.</span>
                    </div>
                </td>
            </tr>
        `;
        return;
    }

    body.innerHTML = state.items.map(item => {
        const tenant = item.tenant || {};
        const building = item.building || {};
        const unit = item.unit || {};
        const category = item.category || {};
        const priority = item.priority || "Medium";
        const status = item.status || "New";
        const selected = state.selected.has(item.id);

        return `
            <tr
                data-incident-id="${item.id}"
                class="${selected ? "selected" : ""}"
                tabindex="0">

                <td class="checkbox-column">
                    <input
                        class="incident-checkbox"
                        type="checkbox"
                        data-id="${item.id}"
                        ${selected ? "checked" : ""}
                        aria-label="Select ${escapeHtml(item.ticket_number || "")}">
                </td>

                <td>
                    <span class="ticket-link">
                        ${escapeHtml(item.ticket_number || `#${item.id}`)}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${formatDate(item.issued_at || item.created_at)}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${formatDate(item.resolved_at || item.closed_at)}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${escapeHtml(building.building_name || item.building_name || "—")}
                    </span>

                    <span class="cell-secondary">
                        ${escapeHtml(unit.unit_number || item.unit_number || "No unit")}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${escapeHtml(
                            tenant.tenant_name ||
                            item.tenant_name ||
                            item.issued_by_name ||
                            "—"
                        )}
                    </span>

                    <span class="cell-secondary">
                        ${escapeHtml(tenant.phone || "")}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${escapeHtml(
                            category.category_name ||
                            item.issued_category ||
                            "—"
                        )}
                    </span>

                    <span class="cell-secondary">
                        ${escapeHtml(
                            item.incident_type?.type_name ||
                            item.issued_type ||
                            ""
                        )}
                    </span>
                </td>

                <td>
                    <span class="cell-primary">
                        ${escapeHtml(getAssignedTechnicianName(item))}
                    </span>

                    <span class="cell-secondary">
                        ${escapeHtml(getAssignmentStatus(item))}
                    </span>
                </td>

                <td>
                    <span class="incident-badge priority-${slug(priority)}">
                        ${escapeHtml(priority)}
                    </span>
                </td>

                <td>
                    <span class="incident-badge status-badge status-${slug(status)}">
                        ${escapeHtml(status)}
                    </span>
                </td>
            </tr>
        `;
    }).join("");

    body.querySelectorAll("tr[data-incident-id]").forEach(row => {
        row.addEventListener("click", event => {
            if (event.target.closest("input, button, a")) {
                return;
            }

            openIncident(Number(row.dataset.incidentId));
        });
    });

    body.querySelectorAll(".incident-checkbox").forEach(checkbox => {
        checkbox.addEventListener("click", event => {
            event.stopPropagation();
        });

        checkbox.addEventListener("change", event => {
            const id = Number(event.target.dataset.id);

            if (event.target.checked) {
                state.selected.add(id);
            } else {
                state.selected.delete(id);
            }

            renderIncidentRows();
            updateSelectionBar();
        });
    });
}
function renderSlaCell(sla) {
    const status = String(sla.status || sla.sla_status || "").toLowerCase();
    if (sla.is_breached || status.includes("breach")) return `<span class="sla-breached"><i class="bi bi-exclamation-circle"></i> Breached</span>`;
    if (status.includes("warning") || status.includes("risk")) return `<span class="sla-warning"><i class="bi bi-hourglass-split"></i> At risk</span>`;
    return `<span class="sla-ok"><i class="bi bi-check-circle"></i> Within SLA</span>`;
}

function renderPagination() {
    const pages = totalPages();
    const safePage = Math.min(Math.max(state.page, 1), pages);
    state.page = safePage;
    const start = state.total ? (safePage - 1) * state.pageSize + 1 : 0;
    const end = Math.min(safePage * state.pageSize, state.total);

    byId("incidentPageInfo").textContent = `Showing ${start}–${end} of ${state.total.toLocaleString("en-IN")}`;
    byId("incidentResultSummary").textContent = `${state.total.toLocaleString("en-IN")} incident record(s) found`;
    byId("incidentCurrentPage").textContent = `Page ${safePage} of ${pages}`;

    const atFirst = safePage <= 1;
    const atLast = safePage >= pages;
    byId("firstIncidentPage").disabled = atFirst;
    byId("previousIncidentPage").disabled = atFirst;
    byId("nextIncidentPage").disabled = atLast;
    byId("lastIncidentPage").disabled = atLast;
}

function totalPages() { return Math.max(1, Math.ceil(state.total / state.pageSize)); }
function goToPage(page) {
    if (page < 1 || page > totalPages() || page === state.page) return;
    state.page = page;
    loadIncidents();
}

function applyFilters() {
    state.filters = {
        building_id: dropdownValue("filterBuilding"),
        category_id: dropdownValue("filterCategory"),
        priority: dropdownValue("filterPriority"),
        incident_status: dropdownValue("filterStatus"),
        technician_id: dropdownValue("filterTechnician")
    };

    state.page = 1;
    updateFilterSummary();
    loadIncidents();
}

function resetFilters() {
    [
        "filterBuilding",
        "filterCategory",
        "filterPriority",
        "filterStatus",
        "filterTechnician"
    ].forEach(clearDropdown);

    state.filters = {
        building_id: "",
        category_id: "",
        priority: "",
        incident_status: "",
        technician_id: ""
    };

    state.page = 1;
    updateFilterSummary();
    loadIncidents();
}

function updateFilterSummary() {
    const active = Object.entries(state.filters).filter(([,value]) => value);
    byId("activeFilterSummary").textContent = active.length ? `${active.length} filter(s) applied` : "No filters applied";
}

async function loadMasters() {
    const [
        buildings,
        categories,
        types,
        tenants,
        units,
        technicians
    ] = await Promise.all([
        safeList(API.buildings),
        safeList(API.categories),
        safeList(API.types),
        safeList(API.tenants),
        safeList(API.units),
        safeList(API.technicians)
    ]);

    state.masters = {
        buildings,
        categories,
        types,
        tenants,
        units,
        technicians
    };

    populateMasterDropdowns();
}

async function safeList(url) {
    try { return normalizeListResponse(await fetchJson(`${url}?limit=100`)).items; }
    catch { return []; }
}

function initializeDropdowns() {
    document.querySelectorAll(".searchable-dropdown").forEach(root => {
        const input = root.querySelector("[data-sd-input]");
        const panel = root.querySelector("[data-sd-panel]");
        const clear = root.querySelector("[data-sd-clear]");
        const toggle = root.querySelector("[data-sd-toggle]");
        state.dropdowns.set(root.id, { root, input, panel, clear, toggle, options: [] });

        input.addEventListener("focus", () => openDropdown(root.id));
        input.addEventListener("input", () => renderDropdownOptions(root.id, input.value));
        toggle.addEventListener("click", event => { event.stopPropagation(); panel.hidden ? openDropdown(root.id) : closeDropdown(root.id); });
        clear.addEventListener("click", event => { event.stopPropagation(); clearDropdown(root.id); });
    });

    document.addEventListener("click", event => {
        state.dropdowns.forEach((dropdown, id) => {
            if (!dropdown.root.contains(event.target)) closeDropdown(id);
        });
    });
}

function populateMasterDropdowns() {
    setDropdownOptions("filterBuilding", state.masters.buildings.map(buildingOption));
    setDropdownOptions("filterCategory", state.masters.categories.map(categoryOption));
    setDropdownOptions("filterStatus", statusOptions());
    setDropdownOptions("filterPriority", priorityOptions());
    setDropdownOptions("filterTechnician",state.masters.technicians.map(technicianOption));

    setDropdownOptions("wizardBuilding", state.masters.buildings.map(buildingOption));
    setDropdownOptions("wizardUnit", state.masters.units.map(unitOption));
    setDropdownOptions("wizardTenant", state.masters.tenants.map(tenantOption));
    setDropdownOptions("wizardScope", ["Unit","Floor","Building","Common Area","Neighbouring Concern","General"].map(value => ({value,label:value})));
    setDropdownOptions("wizardCategory", state.masters.categories.map(categoryOption));
    setDropdownOptions("wizardType", state.masters.types.map(typeOption));
    setDropdownOptions("wizardPriority", priorityOptions());
}

function setDropdownOptions(id, options) {
    const dropdown = state.dropdowns.get(id);
    if (!dropdown) return;
    dropdown.options = options.filter(item => item.value !== undefined && item.value !== null);
    renderDropdownOptions(id, "");
}

function openDropdown(id) {
    state.dropdowns.forEach((_, otherId) => otherId !== id && closeDropdown(otherId));
    const dropdown = state.dropdowns.get(id);
    if (!dropdown) return;
    dropdown.panel.hidden = false;
    dropdown.input.setAttribute("aria-expanded", "true");
    renderDropdownOptions(id, dropdown.input.value);
}

function closeDropdown(id) {
    const dropdown = state.dropdowns.get(id);
    if (!dropdown) return;
    dropdown.panel.hidden = true;
    dropdown.input.setAttribute("aria-expanded", "false");
}

function renderDropdownOptions(id, term) {
    const dropdown = state.dropdowns.get(id);
    if (!dropdown) return;
    const query = String(term || "").trim().toLowerCase();
    const options = dropdown.options.filter(item => item.label.toLowerCase().includes(query)).slice(0, 100);
    dropdown.panel.innerHTML = options.map(item => `
        <button class="sd-option" type="button" data-value="${escapeAttr(item.value)}">${escapeHtml(item.label)}</button>
    `).join("");
    dropdown.root.querySelector("[data-sd-empty]").classList.toggle("hidden", options.length > 0);

    dropdown.panel.querySelectorAll(".sd-option").forEach(button => {
        button.addEventListener("click", () => selectDropdown(id, button.dataset.value));
    });
}

function selectDropdown(id, value) {
    const dropdown = state.dropdowns.get(id);
    const option = dropdown.options.find(item => String(item.value) === String(value));
    if (!option) return;
    dropdown.root.querySelector("[data-sd-value]").value = option.value;
    dropdown.input.value = option.label;
    dropdown.clear.classList.remove("hidden");
    closeDropdown(id);

    if (id === "wizardBuilding") filterWizardUnits(option.value);
    if (id === "wizardUnit") filterWizardTenants(option.value);
    if (id === "wizardCategory") filterWizardTypes(option.value);
}

function clearDropdown(id) {
    const dropdown = state.dropdowns.get(id);
    if (!dropdown) return;
    dropdown.root.querySelector("[data-sd-value]").value = "";
    dropdown.input.value = "";
    dropdown.clear.classList.add("hidden");
    renderDropdownOptions(id, "");
}

function dropdownValue(id) { return state.dropdowns.get(id)?.root.querySelector("[data-sd-value]")?.value || ""; }
function dropdownLabel(id) { return state.dropdowns.get(id)?.input.value || ""; }

function filterWizardUnits(buildingId) {
    clearDropdown("wizardUnit"); clearDropdown("wizardTenant");
    const units = state.masters.units.filter(item => String(item.building_id) === String(buildingId));
    setDropdownOptions("wizardUnit", units.map(unitOption));
}
function filterWizardTenants(unitId) {
    clearDropdown("wizardTenant");
    const tenants = state.masters.tenants.filter(item => String(item.unit_id) === String(unitId));
    setDropdownOptions("wizardTenant", tenants.map(tenantOption));
}
function filterWizardTypes(categoryId) {
    clearDropdown("wizardType");
    const types = state.masters.types.filter(item => String(item.category_id) === String(categoryId));
    setDropdownOptions("wizardType", types.map(typeOption));
}

function initializeWizard() {
    byId("openIncidentWizard")?.addEventListener("click", openWizard);
    byId("closeIncidentWizard")?.addEventListener("click", closeWizard);
    byId("cancelIncidentWizard")?.addEventListener("click", closeWizard);
    document.querySelector("[data-wizard-next]")?.addEventListener("click", nextWizardStep);
    document.querySelector("[data-wizard-previous]")?.addEventListener("click", previousWizardStep);
    byId("incidentWizardForm")?.addEventListener("submit", submitIncident);
    byId("wizardAttachments")?.addEventListener("change", renderFileList);
    renderWizardStep();
}

function openWizard() {
    state.wizardStep = 1;
    renderWizardStep();
    byId("incidentWizardModal").classList.remove("hidden");
    document.body.style.overflow = "hidden";
}
function closeWizard() {
    byId("incidentWizardModal").classList.add("hidden");
    document.body.style.overflow = "";
}
function nextWizardStep() {
    if (!validateWizardStep(state.wizardStep)) return;
    if (state.wizardStep < 4) state.wizardStep += 1;
    if (state.wizardStep === 4) renderReview();
    renderWizardStep();
}
function previousWizardStep() { if (state.wizardStep > 1) state.wizardStep -= 1; renderWizardStep(); }

function renderWizardStep() {
    document.querySelectorAll("[data-wizard-step]").forEach((step, index) => step.classList.toggle("hidden", index + 1 !== state.wizardStep));
    document.querySelectorAll("[data-wizard-indicator]").forEach((item, index) => {
        item.classList.toggle("active", index + 1 === state.wizardStep);
        item.classList.toggle("complete", index + 1 < state.wizardStep);
    });
    document.querySelector("[data-wizard-previous]").classList.toggle("hidden", state.wizardStep === 1);
    document.querySelector("[data-wizard-next]").classList.toggle("hidden", state.wizardStep === 4);
    document.querySelector("[data-wizard-submit]").classList.toggle("hidden", state.wizardStep !== 4);
}

function validateWizardStep(step) {
    const required = step === 1
        ? [["wizardBuilding","Building"],["wizardTenant","Tenant"]]
        : step === 2
            ? [["wizardScope","Scope"],["wizardCategory","Category"],["wizardType","Incident type"],["wizardPriority","Priority"]]
            : [];

    for (const [id, label] of required) {
        if (!dropdownValue(id)) { showToast(`${label} is required.`, "danger"); return false; }
    }
    if (step === 3 && !byId("wizardDescription").value.trim()) {
        showToast("Description is required.", "danger"); return false;
    }
    return true;
}

function renderReview() {
    const entries = [
        ["Building", dropdownLabel("wizardBuilding")],
        ["Unit", dropdownLabel("wizardUnit") || "Not applicable"],
        ["Tenant", dropdownLabel("wizardTenant")],
        ["Scope", dropdownLabel("wizardScope")],
        ["Category", dropdownLabel("wizardCategory")],
        ["Incident Type", dropdownLabel("wizardType")],
        ["Priority", dropdownLabel("wizardPriority")],
        ["Issued By", byId("wizardIssuedBy").value.trim()],
        ["Preferred Visit", [byId("wizardPreferredDate").value, byId("wizardPreferredTime").value].filter(Boolean).join(" ") || "Not specified"],
        ["Description", byId("wizardDescription").value.trim()]
    ];
    byId("incidentReview").innerHTML = entries.map(([label,value]) => `
        <div class="review-item"><span>${escapeHtml(label)}</span><strong>${escapeHtml(value || "—")}</strong></div>
    `).join("");
}

async function submitIncident(event) {
    event.preventDefault();
    if (!validateWizardStep(3)) return;
    const button = document.querySelector("[data-wizard-submit]");
    setButtonLoading(button, true, "Creating");

    const payload = {
        tenant_id: Number(dropdownValue("wizardTenant")),
        category_id: Number(dropdownValue("wizardCategory")),
        incident_type_id: Number(dropdownValue("wizardType")),
        incident_scope: dropdownValue("wizardScope"),
        priority: dropdownValue("wizardPriority"),
        issue_description: byId("wizardDescription").value.trim(),
        issued_by_name: byId("wizardIssuedBy").value.trim() || "Administrator",
        preferred_visit_date: byId("wizardPreferredDate").value || null,
        preferred_visit_time: byId("wizardPreferredTime").value || null
    };

    try {
        const created = await fetchJson(API.incidents, {
            method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)
        });
        closeWizard();
        resetWizard();
        state.page = 1;
        await Promise.all([loadSummary(), loadIncidents()]);
        showToast(`Incident ${created.ticket_number || ""} created successfully.`, "success");
    } catch (error) {
        showToast(error.message, "danger");
    } finally {
        setButtonLoading(button, false);
    }
}

function resetWizard() {
    byId("incidentWizardForm").reset();
    ["wizardBuilding","wizardUnit","wizardTenant","wizardScope","wizardCategory","wizardType","wizardPriority"].forEach(clearDropdown);
    state.wizardStep = 1;
    byId("wizardFileList").innerHTML = "";
    populateMasterDropdowns();
    renderWizardStep();
}

function renderFileList() {
    const files = [...byId("wizardAttachments").files];
    byId("wizardFileList").innerHTML = files.length ? files.map(file => `<div><i class="bi bi-paperclip"></i> ${escapeHtml(file.name)}</div>`).join("") : "";
}

async function openIncident(id) {
    const drawer = byId("incidentDrawer");
    const overlay = byId("incidentDrawerOverlay");
    const drawerBody = byId("incidentDrawerBody");

    if (!drawer || !overlay || !drawerBody) {
        console.error("Incident drawer elements are missing.");
        return;
    }

    state.activeIncident =
        state.items.find(item => Number(item.id) === Number(id)) || { id };

    state.editMode = false;

    drawer.classList.add("open");
    overlay.classList.add("open");

    drawer.setAttribute("aria-hidden", "false");
    overlay.setAttribute("aria-hidden", "false");

    document.body.style.overflow = "hidden";

    byId("drawerTicketNumber").textContent = "Loading incident...";
    byId("drawerSubtitle").textContent = "";

    drawerBody.innerHTML = `
        <div class="drawer-empty">
            Loading incident details...
        </div>
    `;

    try {
        const detail = await fetchJson(`${API.incidents}/${id}`);

        state.activeIncident = {
            ...state.activeIncident,
            ...detail
        };

        renderActiveIncident();
    } catch (error) {
        console.error("Unable to load incident:", error);

        drawerBody.innerHTML = `
            <div class="drawer-empty">
                <strong>Unable to load incident details</strong>
                <span>${escapeHtml(error.message)}</span>
            </div>
        `;
    }
}
function renderActiveIncident() {
    const item = state.activeIncident;

    if (!item) {
        return;
    }

    byId("drawerTicketNumber").textContent =
        item.ticket_number ||
        item.ticket_no ||
        `Incident #${item.id}`;

    byId("drawerSubtitle").textContent =
        `${item.status || "New"} • ${item.priority || "Medium"} priority`;

    byId("editIncidentDrawer")
        ?.classList.toggle("hidden", state.editMode);

    byId("saveIncidentDrawer")
        ?.classList.toggle("hidden", !state.editMode);

    byId("cancelIncidentEdit")
        ?.classList.toggle("hidden", !state.editMode);

    const tabs = document.querySelector(".drawer-tabs");

    if (tabs) {
        tabs.classList.toggle("drawer-tabs-disabled", state.editMode);
    }

    byId("incidentDrawerBody").innerHTML =
        state.editMode
            ? renderEditForm(item)
            : renderDrawer(item);

    activateDrawerTab("overview");
}

function closeDrawer() {
    const drawer = byId("incidentDrawer");
    const overlay = byId("incidentDrawerOverlay");

    drawer?.classList.remove("open");
    overlay?.classList.remove("open");

    drawer?.setAttribute("aria-hidden", "true");
    overlay?.setAttribute("aria-hidden", "true");

    document.body.style.overflow = "";

    state.activeIncident = null;
    state.editMode = false;
}
    

function renderDrawer(item) {
    const tenant = item.tenant || {};
    const building = item.building || {};
    const unit = item.unit || {};
    const category = item.category || {};
    const incidentType = item.incident_type || {};

    const assignment =
        item.current_assignment ||
        item.assignment ||
        (Array.isArray(item.assignments)
            ? item.assignments[item.assignments.length - 1]
            : null) ||
        {};

    const technician =
        getAssignedTechnicianName(item) ||
        item.technician ||
        item.assigned_technician ||
        {};

    const vendor =
        assignment.vendor ||
        item.vendor ||
        {};

    const history = Array.isArray(item.history)
        ? [...item.history].sort(
            (a, b) =>
                new Date(b.created_at || 0) -
                new Date(a.created_at || 0)
        )
        : [];

    const messages =
        item.messages ||
        item.chat_messages ||
        item.conversation ||
        [];

    const attachments =
        item.attachments ||
        item.files ||
        item.incident_attachments ||
        [];

    const resolution =
        item.resolution ||
        item.resolution_report ||
        {};

    return `
        <!-- OVERVIEW -->
        <div
            class="drawer-panel active"
            data-drawer-panel="overview">

            ${drawerSection("Overview", `
                <div class="drawer-grid">
                    ${drawerField("Status", item.status)}
                    ${drawerField("Priority", item.priority)}
                    ${drawerField(
                        "Scope",
                        item.incident_scope || item.issued_scope
                    )}
                    ${drawerField(
                        "Category",
                        category.category_name ||
                        item.issued_category
                    )}
                    ${drawerField(
                        "Incident Type",
                        incidentType.type_name ||
                        item.issued_type
                    )}
                    ${drawerField(
                        "Issued At",
                        formatDate(
                            item.issued_at ||
                            item.created_at
                        )
                    )}
                    ${drawerField(
                        "Resolved At",
                        formatDate(
                            item.resolved_at ||
                            item.closed_at
                        )
                    )}
                    ${drawerField(
                        "Issued By",
                        item.issued_by_name
                    )}
                </div>
            `)}

            ${drawerSection("Location & Tenant", `
                <div class="drawer-grid">
                    ${drawerField(
                        "City",
                        building.city?.city_name ||
                        building.city ||
                        item.city_name
                    )}
                    ${drawerField(
                        "Area",
                        building.area?.area_name ||
                        building.area ||
                        item.area_name
                    )}
                    ${drawerField(
                        "Building",
                        building.building_name ||
                        item.building_name
                    )}
                    ${drawerField(
                        "Unit",
                        unit.unit_number ||
                        item.unit_number ||
                        "Not applicable"
                    )}
                    ${drawerField(
                        "Tenant Code",
                        tenant.tenant_code ||
                        item.tenant_code
                    )}
                    ${drawerField(
                        "Tenant",
                        tenant.tenant_name ||
                        tenant.name ||
                        item.tenant_name
                    )}
                    ${drawerField(
                        "Phone",
                        tenant.phone ||
                        item.tenant_phone
                    )}
                    ${drawerField(
                        "Email",
                        tenant.email ||
                        item.tenant_email
                    )}
                </div>
            `)}

            ${drawerSection("Description", `
                <div class="drawer-description">
                    ${escapeHtml(
                        item.issue_description ||
                        item.description ||
                        "No description provided."
                    )}
                </div>
            `)}
        </div>

        <!-- ASSIGNMENT & WORK -->
        <div
            class="drawer-panel"
            data-drawer-panel="assignment">

            ${drawerSection("Current Assignment", `
                ${
                    Object.keys(assignment).length
                        ? `
                            <div class="drawer-grid">
                                ${drawerField(
                                    "Technician",
                                    technician.technician_name ||
                                    technician.full_name ||
                                    technician.name ||
                                    item.assigned_technician_name ||
                                    "Unassigned"
                                )}
                                ${drawerField(
                                    "Technician Phone",
                                    technician.phone ||
                                    technician.mobile
                                )}
                                ${drawerField(
                                    "Vendor",
                                    vendor.vendor_company ||
                                    vendor.company_name ||
                                    vendor.name
                                )}
                                ${drawerField(
                                    "Assignment Type",
                                    assignment.assignment_type
                                )}
                                ${drawerField(
                                    "Assignment Status",
                                    assignment.assignment_status ||
                                    assignment.status
                                )}
                                ${drawerField(
                                    "Assigned At",
                                    formatDate(
                                        assignment.assigned_at ||
                                        item.assigned_at
                                    )
                                )}
                                ${drawerField(
                                    "Accepted At",
                                    formatDate(
                                        assignment.accepted_at ||
                                        item.accepted_at
                                    )
                                )}
                                ${drawerField(
                                    "Declined At",
                                    formatDate(
                                        assignment.declined_at ||
                                        item.declined_at
                                    )
                                )}
                                ${drawerField(
                                    "Decline Reason",
                                    assignment.decline_reason
                                )}
                            </div>
                        `
                        : `
                            <div class="drawer-empty">
                                No assignment information is available for this incident.
                            </div>
                        `
                }
            `)}

            ${drawerSection("Work Progress", renderWorkProgress(item))}
        </div>

        <!-- TIMELINE -->
        <div
            class="drawer-panel"
            data-drawer-panel="timeline">

            ${drawerSection(
                "Complete Activity Timeline",
                renderIncidentTimeline(history, item)
            )}
        </div>

        <!-- CONVERSATION -->
        <div
            class="drawer-panel"
            data-drawer-panel="chat">

            ${drawerSection(
                "Conversation History",
                renderIncidentMessages(messages)
            )}
        </div>

        <!-- FILES -->
        <div
            class="drawer-panel"
            data-drawer-panel="attachments">

            ${drawerSection(
                "Attachments & Evidence",
                renderIncidentAttachments(attachments)
            )}

            ${drawerSection(
                "Resolution Report",
                renderResolutionReport(item, resolution)
            )}
        </div>
    `;
}
function drawerSection(title, content) {
    return `
        <section class="drawer-section">
            <h3>${escapeHtml(title)}</h3>
            ${content}
        </section>
    `;
}

function drawerField(label, value) {
    const displayValue =
        value === null ||
        value === undefined ||
        value === ""
            ? "—"
            : String(value);

    return `
        <div class="drawer-field">
            <span>${escapeHtml(label)}</span>
            <strong>${escapeHtml(displayValue)}</strong>
        </div>
    `;
}
function activateDrawerTab(tabName) {
    if (state.editMode && tabName !== "overview") {
        return;
    }

    document
        .querySelectorAll("[data-drawer-tab]")
        .forEach(button => {
            button.classList.toggle(
                "active",
                button.dataset.drawerTab === tabName
            );
        });

    document
        .querySelectorAll("[data-drawer-panel]")
        .forEach(panel => {
            panel.classList.toggle(
                "active",
                panel.dataset.drawerPanel === tabName
            );
        });
}
function renderWorkProgress(item) {
    const stages = [
        {
            label: "Assigned",
            value: item.assigned_at
        },
        {
            label: "Accepted",
            value: item.accepted_at
        },
        {
            label: "Travelling",
            value:
                item.traveling_at ||
                item.travelling_at
        },
        {
            label: "Arrived",
            value: item.arrived_at
        },
        {
            label: "Work Started",
            value: item.work_started_at
        },
        {
            label: "Work Paused",
            value: item.work_paused_at
        },
        {
            label: "Work Resumed",
            value: item.work_resumed_at
        },
        {
            label: "Work Completed",
            value: item.work_completed_at
        },
        {
            label: "Verified",
            value: item.verified_at
        },
        {
            label: "Resolved",
            value: item.resolved_at
        },
        {
            label: "Closed",
            value: item.closed_at
        }
    ].filter(stage => stage.value);

    if (!stages.length) {
        return `
            <div class="drawer-empty">
                Work has not started for this incident.
            </div>
        `;
    }

    return `
        <div class="work-stage-grid">
            ${stages.map(stage => `
                <div class="progress-stage">
                    <i class="bi bi-check2-circle"></i>

                    <span>
                        <strong>
                            ${escapeHtml(stage.label)}
                        </strong>

                        <small>
                            ${formatDate(stage.value)}
                        </small>
                    </span>
                </div>
            `).join("")}
        </div>
    `;
}
function renderIncidentTimeline(history, item) {
    if (!history.length) {
        return `
            <div class="timeline">
                <div class="timeline-item">
                    <strong>Ticket Created</strong>

                    <small>
                        ${formatDate(
                            item.issued_at ||
                            item.created_at
                        )}
                    </small>
                </div>
            </div>
        `;
    }

    return `
        <div class="timeline">
            ${history.map(event => `
                <div class="timeline-item">
                    <strong>
                        ${escapeHtml(
                            event.event_type ||
                            "Incident Updated"
                        )}
                    </strong>

                    <small>
                        ${escapeHtml(
                            event.changed_by_name ||
                            event.changed_by_role ||
                            "System"
                        )}
                        •
                        ${formatDate(event.created_at)}
                    </small>

                    ${
                        event.old_status ||
                        event.new_status
                            ? `
                                <small>
                                    ${escapeHtml(
                                        event.old_status || "—"
                                    )}
                                    →
                                    ${escapeHtml(
                                        event.new_status || "—"
                                    )}
                                </small>
                            `
                            : ""
                    }

                    ${
                        event.remarks
                            ? `
                                <p>
                                    ${escapeHtml(event.remarks)}
                                </p>
                            `
                            : ""
                    }
                </div>
            `).join("")}
        </div>
    `;
}

function renderIncidentMessages(messages) {
    if (!Array.isArray(messages) || !messages.length) {
        return `
            <div class="drawer-empty">
                No conversation messages are available.
            </div>
        `;
    }

    return `
        <div class="incident-chat">
            ${messages.map(message => {
                const role =
                    message.sender_role ||
                    message.role ||
                    "System";

                return `
                    <article class="chat-message role-${slug(role)}">
                        <div class="chat-message-meta">
                            <strong>
                                ${escapeHtml(
                                    message.sender_name ||
                                    role
                                )}
                            </strong>

                            <span>
                                ${escapeHtml(role)}
                                •
                                ${formatDate(
                                    message.created_at ||
                                    message.sent_at
                                )}
                            </span>
                        </div>

                        <p>
                            ${escapeHtml(
                                message.message ||
                                message.content ||
                                message.text ||
                                ""
                            )}
                        </p>
                    </article>
                `;
            }).join("")}
        </div>
    `;
}

function renderIncidentAttachments(files) {
    if (!Array.isArray(files) || !files.length) {
        return `
            <div class="drawer-empty">
                No attachments have been uploaded.
            </div>
        `;
    }

    return `
        <div class="attachment-grid">
            ${files.map(file => {
                const url =
                    file.url ||
                    file.file_url ||
                    file.download_url ||
                    "#";

                const name =
                    file.filename ||
                    file.file_name ||
                    file.name ||
                    "Attachment";

                return `
                    <article class="attachment-card">
                        <div class="attachment-file-icon">
                            <i class="bi bi-file-earmark"></i>
                        </div>

                        <div>
                            <strong>
                                ${escapeHtml(name)}
                            </strong>

                            <small>
                                ${escapeHtml(
                                    file.attachment_type ||
                                    file.mime_type ||
                                    "File"
                                )}
                            </small>
                        </div>

                        <a
                            class="btn btn-secondary"
                            href="${escapeAttr(url)}"
                            target="_blank"
                            rel="noopener">
                            Open
                        </a>
                    </article>
                `;
            }).join("")}
        </div>
    `;
}
function renderResolutionReport(item, resolution) {
    const pdfUrl =
        resolution.report_pdf_url ||
        resolution.pdf_url ||
        item.resolution_report_pdf_url ||
        item.report_pdf_url;

    const hasResolution =
        Object.keys(resolution).length > 0 ||
        item.resolved_at ||
        item.closed_at;

    if (!hasResolution && !pdfUrl) {
        return `
            <div class="drawer-empty">
                No resolution report has been submitted.
            </div>
        `;
    }

    return `
        <div class="drawer-grid">
            ${drawerField(
                "Resolution Type",
                resolution.resolution_type_name ||
                resolution.resolution_type
            )}

            ${drawerField(
                "Report Status",
                resolution.approval_status ||
                resolution.status ||
                (
                    item.resolved_at
                        ? "Completed"
                        : "Pending"
                )
            )}

            ${drawerField(
                "Root Cause",
                resolution.root_cause
            )}

            ${drawerField(
                "Corrective Action",
                resolution.corrective_action
            )}

            ${drawerField(
                "Labour Hours",
                resolution.labour_hours
            )}

            ${drawerField(
                "Resolved By",
                resolution.resolved_by_name ||
                item.resolved_by_name
            )}

            ${drawerField(
                "Resolved At",
                formatDate(
                    resolution.resolved_at ||
                    item.resolved_at
                )
            )}
        </div>

        ${
            pdfUrl
                ? `
                    <article class="resolution-pdf-card">
                        <div class="resolution-pdf-icon">
                            <i class="bi bi-file-earmark-pdf-fill"></i>
                        </div>

                        <div class="resolution-pdf-content">
                            <strong>
                                ${escapeHtml(
                                    resolution.report_pdf_name ||
                                    `${item.ticket_number}-Resolution-Report.pdf`
                                )}
                            </strong>

                            <small>
                                Official TenantCare resolution report
                            </small>
                        </div>

                        <div class="resolution-pdf-actions">
                            <a
                                class="btn btn-secondary"
                                href="${escapeAttr(pdfUrl)}"
                                target="_blank"
                                rel="noopener">
                                <i class="bi bi-eye"></i>
                                View PDF
                            </a>

                            <a
                                class="btn btn-primary"
                                href="${escapeAttr(pdfUrl)}"
                                download>
                                <i class="bi bi-download"></i>
                                Download
                            </a>
                        </div>
                    </article>
                `
                : `
                    <div class="drawer-empty compact">
                        Resolution information exists, but no PDF has been generated.
                    </div>
                `
        }
    `;
}
function startIncidentEdit() {
    if (!state.activeIncident) {
        return;
    }

    state.editMode = true;
    renderActiveIncident();
}

function cancelIncidentEdit() {
    state.editMode = false;
    renderActiveIncident();
}

function renderEditForm(item) {
    return `
        <div
            class="drawer-panel active"
            data-drawer-panel="overview">

            ${drawerSection("Edit Incident", `
                <div class="drawer-form-grid">

                    <label class="drawer-input-group">
                        <span>Status</span>

                        <select id="drawerEditStatus">
                            ${statusOptions().map(option => `
                                <option
                                    value="${escapeAttr(option.value)}"
                                    ${
                                        option.value === item.status
                                            ? "selected"
                                            : ""
                                    }>
                                    ${escapeHtml(option.label)}
                                </option>
                            `).join("")}
                        </select>
                    </label>

                    <label class="drawer-input-group">
                        <span>Priority</span>

                        <select id="drawerEditPriority">
                            ${priorityOptions().map(option => `
                                <option
                                    value="${escapeAttr(option.value)}"
                                    ${
                                        option.value === item.priority
                                            ? "selected"
                                            : ""
                                    }>
                                    ${escapeHtml(option.label)}
                                </option>
                            `).join("")}
                        </select>
                    </label>

                    <label class="drawer-input-group drawer-input-wide">
                        <span>Description</span>

                        <textarea
                            id="drawerEditDescription"
                            rows="6">${escapeHtml(
                                item.issue_description ||
                                item.description ||
                                ""
                            )}</textarea>
                    </label>

                    <label class="drawer-input-group drawer-input-wide">
                        <span>Admin Remarks</span>

                        <textarea
                            id="drawerEditRemarks"
                            rows="3"
                            placeholder="Reason for this update"></textarea>
                    </label>
                </div>
            `)}
        </div>
    `;
}
async function saveIncidentChanges() {
    if (!state.activeIncident) {
        return;
    }

    const payload = {
        status: byId("drawerEditStatus")?.value,
        priority: byId("drawerEditPriority")?.value,
        issue_description:
            byId("drawerEditDescription")
                ?.value
                .trim(),
        admin_remarks:
            byId("drawerEditRemarks")
                ?.value
                .trim() || null
    };

    const button = byId("saveIncidentDrawer");

    setButtonLoading(button, true, "Saving");

    try {
        let updated;

        try {
            updated = await fetchJson(
                `${API.incidents}/${state.activeIncident.id}`,
                {
                    method: "PATCH",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(payload)
                }
            );
        } catch (patchError) {
            if (
                !patchError.message.includes("404") &&
                !patchError.message.includes("405")
            ) {
                throw patchError;
            }

            updated = await fetchJson(
                `${API.incidents}/${state.activeIncident.id}`,
                {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(payload)
                }
            );
        }

        state.activeIncident = {
            ...state.activeIncident,
            ...updated
        };

        state.editMode = false;

        await Promise.allSettled([
            loadIncidents(),
            loadSummary()
        ]);

        renderActiveIncident();

        showToast(
            "Incident updated successfully.",
            "success"
        );
    } catch (error) {
        showToast(error.message, "danger");
    } finally {
        setButtonLoading(button, false);
    }
}



function openRowMenu(button, id) {
    document.querySelector(".row-action-menu")?.remove();
    const rect = button.getBoundingClientRect();
    const menu = document.createElement("div");
    menu.className = "row-action-menu";
    menu.style.top = `${Math.min(rect.bottom + 6, window.innerHeight - 100)}px`;
    menu.style.left = `${Math.max(10, rect.right - 170)}px`;
    menu.innerHTML = `<button type="button"><i class="bi bi-eye"></i> View incident</button>`;
    menu.querySelector("button").addEventListener("click", () => openIncident(id));
    document.body.appendChild(menu);
}

function updateSelectionBar() {
    byId("selectedIncidentCount").textContent = state.selected.size;
    byId("bulkActionBar").classList.toggle("hidden", state.selected.size === 0);
    const allVisible = state.items.length > 0 && state.items.every(item => state.selected.has(item.id));
    byId("selectAllIncidents").checked = allVisible;
    byId("selectAllIncidents").indeterminate = !allVisible && state.items.some(item => state.selected.has(item.id));
}
function clearSelection() { state.selected.clear(); renderIncidentRows(); updateSelectionBar(); }
function removeMissingSelections() { const ids = new Set(state.items.map(item => item.id)); state.selected.forEach(id => !ids.has(id) && state.selected.delete(id)); }
function selectedItems() { return state.items.filter(item => state.selected.has(item.id)); }

function exportCsv(items) {
    if (!items.length) { showToast("There are no incidents to export.", "danger"); return; }
    const rows = [["Ticket","Created","Building","Unit","Tenant","Category","Priority","Status"]];
    items.forEach(item => rows.push([
        item.ticket_number || "",
        item.issued_at || item.created_at || "",
        item.building?.building_name || item.building_name || "",
        item.unit?.unit_number || item.unit_number || "",
        item.tenant?.tenant_name || item.tenant?.name || item.tenant_name || "",
        item.category?.category_name || item.issued_category || item.category_name || "",
        item.priority || "",
        item.status || ""
    ]));
    const csv = rows.map(row => row.map(value => `"${String(value).replaceAll('"','""')}"`).join(",")).join("\n");
    const blob = new Blob([`\ufeff${csv}`], {type:"text/csv;charset=utf-8"});
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = `tenantcare-incidents-${new Date().toISOString().slice(0,10)}.csv`;
    link.click(); URL.revokeObjectURL(url);
}

async function fetchJson(url, options={}) {
    const response = await fetch(url, {headers:{Accept:"application/json", ...(options.headers || {})}, ...options});
    let payload = null;
    try { payload = await response.json(); } catch {}
    if (!response.ok) throw new Error(payload?.detail || payload?.message || `Request failed (${response.status})`);
    return payload;
}

function setCounter(id, value) {
    const element = byId(id); if (!element) return;
    const target = num(value), start = num(element.textContent.replaceAll(",","")), began = performance.now(), duration = 450;
    function tick(now) {
        const progress = Math.min(1, (now - began) / duration);
        element.textContent = Math.round(start + (target - start) * (1 - Math.pow(1-progress,3))).toLocaleString("en-IN");
        if (progress < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
}
function setButtonLoading(button, loading, label="Loading") {
    if (!button) return;
    if (loading) {
        button.dataset.originalHtml = button.innerHTML;
        button.disabled = true;
        button.innerHTML = `<span class="button-spinner"></span> ${escapeHtml(label)}`;
    } else {
        button.disabled = false;
        button.innerHTML = button.dataset.originalHtml || button.innerHTML;
    }
}
function showToast(message, type="success") {
    const toast = document.createElement("div");
    toast.className = `incident-toast ${type}`;
    toast.textContent = message;
    byId("toastContainer").appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
}
function formatDate(value) {
    if (!value) return "—";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? String(value) : new Intl.DateTimeFormat("en-IN", {dateStyle:"medium", timeStyle:"short"}).format(date);
}
function buildingOption(item) { return {value:item.id, label:item.building_name || item.name || `Building ${item.id}`}; }
function categoryOption(item) { return {value:item.id, label:item.category_name || item.name || `Category ${item.id}`}; }
function typeOption(item) { return {value:item.id, label:item.type_name || item.name || `Type ${item.id}`}; }
function unitOption(item) { return {value:item.id, label:item.unit_number || item.unit_code || `Unit ${item.id}`}; }
function tenantOption(item) { return {value:item.id, label:item.tenant_name || item.name || item.tenant_code || `Tenant ${item.id}`}; }
function getAssignedTechnicianName(item) {
    if (!item.assignments || item.assignments.length === 0) {
        return "Unassigned";
    }

    const latestAssignment = item.assignments.reduce((latest, current) => {
        return current.assignment_sequence > latest.assignment_sequence
            ? current
            : latest;
    });

    return (
        latestAssignment.technician?.technician_name ||
        "Unassigned"
    );
}

function getAssignmentStatus(item) {
    if (!item.assignments || item.assignments.length === 0) {
        return "";
    }

    const latestAssignment = item.assignments.reduce((latest, current) => {
        return current.assignment_sequence > latest.assignment_sequence
            ? current
            : latest;
    });

    return latestAssignment.assignment_status || "";
}
function statusOptions() {
    return ["New","Awaiting Assignment","Assigned","Accepted","Technician En Route","Technician Arrived","In Progress","Paused","Report Pending","Resolved","Closed","Reopened","Cancelled"].map(value => ({value,label:value}));
}
function technicianOption(item) {
    return {
        value: item.id,
        label:
            item.technician_name ||
            item.full_name ||
            item.name ||
            `Technician ${item.id}`
    };
}
function priorityOptions() { return ["Emergency","High","Medium","Low"].map(value => ({value,label:value})); }
function slug(value) { return String(value || "").trim().toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""); }
function num(value) { const result = Number(value); return Number.isFinite(result) ? result : 0; }
function byId(id) { return document.getElementById(id); }
function escapeHtml(value) { const div = document.createElement("div"); div.textContent = value == null ? "" : String(value); return div.innerHTML; }
function escapeAttr(value) { return escapeHtml(value).replaceAll('"',"&quot;"); }

