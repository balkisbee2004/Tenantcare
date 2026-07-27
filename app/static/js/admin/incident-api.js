export class IncidentApi {
    async request(url, options = {}) {
        const response = await fetch(url, {
            ...options,
            headers: {
                ...(options.body instanceof FormData
                    ? {}
                    : options.body
                        ? { "Content-Type": "application/json" }
                        : {}),
                ...(options.headers || {})
            }
        });

        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            throw new Error(
                data.detail ||
                data.message ||
                `Request failed with status ${response.status}.`
            );
        }

        if (response.status === 204) return null;
        return response.json();
    }

    normalise(data) {
        if (Array.isArray(data)) return data;
        if (Array.isArray(data?.items)) return data.items;
        return [];
    }

    listIncidents(params) {
        return this.request(`/api/incidents?${params.toString()}`);
    }

    getIncident(id) {
        return this.request(`/api/incidents/${id}`);
    }

    createIncident(payload) {
        return this.request("/api/incidents", {
            method: "POST",
            body: JSON.stringify(payload)
        });
    }

    updateIncident(id, payload) {
        return this.request(`/api/incidents/${id}`, {
            method: "PATCH",
            body: JSON.stringify(payload)
        });
    }

    deleteIncident(id) {
        return this.request(`/api/incidents/${id}`, {
            method: "DELETE"
        });
    }

    async listBuildings() {
        const data = await this.request("/api/buildings?skip=0&limit=100");
        return this.normalise(data).filter(item => item.is_active !== false);
    }

    async listUnits(buildingId) {
        const endpoints = [
            `/api/units?skip=0&limit=100&building_id=${buildingId}`,
            `/api/buildings/${buildingId}/units?skip=0&limit=100`
        ];

        for (const endpoint of endpoints) {
            try {
                const data = await this.request(endpoint);
                return this.normalise(data).filter(item => item.is_active !== false);
            } catch (_) {
                // Continue to fallback endpoint.
            }
        }

        return [];
    }

    async listTenants(unitId = null, buildingId = null) {
        const params = new URLSearchParams({
            skip: "0",
            limit: "500",
            is_active: "true"
        });

        if (unitId) {
            params.set("unit_id", String(unitId));
        } else if (buildingId) {
            params.set("building_id", String(buildingId));
        }

        return this.normalise(
            await this.request(`/api/tenants?${params.toString()}`)
        );
    }

    async listCategories() {
        return this.normalise(
            await this.request(
                "/api/incident-categories?skip=0&limit=100&active_only=true"
            )
        );
    }

    async listTypes(categoryId) {
        if (!categoryId) return [];

        return this.normalise(
            await this.request(
                `/api/incident-types/category/${categoryId}?active_only=true`
            )
        );
    }

    async uploadAttachments(incidentId, files) {
        if (!files?.length) return [];

        const formData = new FormData();

        [...files].forEach(file => {
            formData.append("files", file);
        });

        return this.request(`/api/incidents/${incidentId}/attachments`, {
            method: "POST",
            body: formData
        });
    }
}
