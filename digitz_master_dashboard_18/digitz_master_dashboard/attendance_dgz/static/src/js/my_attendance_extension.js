/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { AttendanceMenu } from "@hr_attendance/components/attendance_menu/attendance_menu";  // ← most likely name — check source

import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

patch(AttendanceMenu.prototype, {
    setup() {
        super.setup();
        this.rpc = useService("rpc");
        this.dialog = useService("dialog");
        this.employee = useService("orm").getEmployee(); // or however you get current employee
    },

    async onClick() {
        // Check current state (has open attendance?)
        const res = await this.rpc("/hr_attendance/systray/attendance_state", {
            employee_id: this.currentEmployeeId, // adapt according to real context
        });

        if (res.checked_in) {
            // Already checked in → just checkout (no location needed)
            await this.rpc('hr.attendance', 'create_attendance_with_location', [
                this.currentEmployeeId,
                null  // no location on checkout
            ]);
            this.env.bus.trigger('attendance_updated'); // or reload
            location.reload(); // simplest
            return;
        }

        // Not checked in → show location popup
        const locationOptions = await this._getWorkLocations();

        if (!locationOptions || locationOptions.length === 0) {
            this.dialog.add(ConfirmationDialog, {
                title: "Warning",
                body: "No work locations assigned to you.",
                confirmLabel: "OK",
            });
            return;
        }

        // Show OWL-friendly dialog or use legacy Dialog for compatibility
        // For simplicity — using legacy style dialog (still works)
        this._showLocationSelectionDialog(locationOptions);
    },

    async _getWorkLocations() {
        const employee = await this.orm.call("hr.employee", "read", 
            [[this.currentEmployeeId]], 
            ["work_location_ids"]
        );
        
        if (!employee[0]?.work_location_ids?.length) {
            return [];
        }

        const locations = await this.orm.call("work.locations", "read", 
            [employee[0].work_location_ids],
            ["name"]
        );

        return locations.map(loc => ({ id: loc.id, name: loc.name }));
    },

    _showLocationSelectionDialog(locations) {
        const self = this;

        // You can use modern OWL dialog or keep legacy Dialog
        this.dialog.add(ConfirmationDialog, {
            title: "Select Work Location",
            body: `
                <select id="work_location_select">
                    ${locations.map(loc => `<option value="${loc.name}">${loc.name}</option>`).join('')}
                </select>
            `,
            confirm: async () => {
                const selectedName = document.getElementById("work_location_select").value;
                if (!selectedName) return;

                await self.rpc('hr.attendance', 'create_attendance_with_location', [
                    self.currentEmployeeId,
                    selectedName
                ]);
                location.reload();
            },
            cancel: () => {},
            confirmLabel: "Confirm",
            cancelLabel: "Cancel",
        });
    },
});