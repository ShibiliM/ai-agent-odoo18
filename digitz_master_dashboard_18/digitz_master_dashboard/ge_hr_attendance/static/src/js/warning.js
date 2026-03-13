/* @odoo-module */
import core from 'web.core';
import rpc from 'web.rpc';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import { session } from '@web/session';

const QWeb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'WarningIconSystrayDropdown',

    events: {
        'click .o-dropdown': '_onClick',
        'click .o_NotificationListItem': '_openLeadForm',
    },

    init: function (parent, options) {
        this._super(parent, options);
        this._updateSystrayWarning(); // Initial update for admin users
    },

    start: function () {
        return this._super.apply(this, arguments).then(() => {
            this._startPolling(); // Start polling only if widget is initialized
        });
    },

    willUnmount: function () {
        if (this.interval) {
            clearInterval(this.interval);
            console.log('Polling stopped due to widget unmount');
        }
        this._super.apply(this, arguments);
    },

    _onClick: function (ev) {
        ev.preventDefault();
        this._closeOtherSystrays();
        const dropBox = this.$el.find('#systray_notif');
        dropBox.toggle();
        this._updateSystrayWarning();
        ev.stopPropagation();
        $(document).on('click', this._onDocumentClick.bind(this));
    },

    _onDocumentClick: function (ev) {
        const dropBox = this.$el.find('#systray_notif');
        if (!dropBox.is(ev.target) && !dropBox.has(ev.target).length) {
            dropBox.hide();
            $(document).off('click', this._onDocumentClick.bind(this));
        }
    },

    _closeOtherSystrays: function () {
        $('.o_MessagingMenu .o-dropdown')
            .not(this.$el.find('#warning-dropdown'))
            .each(function () {
                $(this).parent().find('.o_MessagingMenu_dropdownMenu').hide();
            });
    },

    _fetchSalesDetails: function () {
        console.log('Fetching sales details (placeholder)');
    },

    _startPolling: function () {
        if (!this.interval) {
            this.interval = setInterval(() => this._updateSystrayWarning(), 30000);
            console.log('Polling started');
        }
    },

    _stopPolling: function () {
        if (this.interval) {
            clearInterval(this.interval);
            this.interval = null;
            console.log('Polling stopped');
        }
    },

    async _updateSystrayWarning() {
        try {
            const lateAttendanceInfo = await rpc.query({
                model: 'hr.attendance',
                method: 'attendance_reminder_attendance',
            });
            const count = Array.isArray(lateAttendanceInfo) ? lateAttendanceInfo.length : 0;
            this.$el.find('#notification_badge').text(count || 0);
            this.$el.find('.systray_notification').html(
                QWeb.render('SystrayWarning', { late_attendance_info: lateAttendanceInfo || [] })
            );

            // Stop polling if no late attendances remain, but keep widget visible
            if (count === 0) {
                console.log('No late attendances left, stopping polling');
                this._stopPolling();
            } else {
                this._startPolling(); // Ensure polling continues if there are notifications
            }
        } catch (error) {
            console.error('Error updating systray warning:', error);
            this.$el.find('#notification_badge').text('!');
            this._stopPolling(); // Stop polling on error to avoid repeated failures
        }
    },

    async _openLeadForm(ev) {
        ev.preventDefault();
        const employeeId = $(ev.currentTarget).data('order-id'); // Assuming employee ID from updated structure

        try {
            await rpc.query({
                model: 'hr.attendance',
                method: 'mark_employee_attendances_processed', // Updated method
                args: [employeeId],
            });
            await this._updateSystrayWarning();

            if (!this.isDestroyed()) {
                await this.do_action({
                    type: 'ir.actions.act_window',
                    res_model: 'hr.employee',
                    views: [[false, 'form']],
                    res_id: employeeId,
                    target: 'current',
                });
                this.$el.find('#systray_notif').hide();
            }
        } catch (error) {
            console.error('Error processing late warning:', error);
            core.bus.trigger('notification', {
                title: 'Error',
                message: 'Failed to process the late warning.',
                type: 'warning',
            });
        }
    },
});

// Check user group and conditionally add the widget
rpc.query({
    model: 'hr.attendance',
    method: 'user_in_groups',
    args: [],
}).then(function (result) {
    console.log('Initial user group check result:', result);
    if (result.is_admin) {
        SystrayMenu.Items.push(SystrayWidget);
    }
}).catch(function (error) {
    console.error('Error during initial user group check:', error);
});

export default SystrayWidget;