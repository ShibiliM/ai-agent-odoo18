/* @odoo-module */
import core from 'web.core';
import SystrayMenu from 'web.SystrayMenu';
import Widget from 'web.Widget';
import { session } from '@web/session';

const QWeb = core.qweb;

const SystrayWidget = Widget.extend({
    template: 'CheckinIconSystrayDropdown',
    events: {
        'click .o-dropdown': '_onClick',
        'click .o_NotificationListItem': '_openLeadForm',
    },

    init: function (parent, options) {
        this._super(parent, options);
        this._updateSystrayCheckin();  // Initial update
    },


    willUnmount: function () {
        if (this.interval) {
            clearInterval(this.interval);
        }
        this._super.apply(this, arguments);
    },

    _onClick: function (ev) {
        ev.preventDefault();
        this._closeOtherSystrays();
        const dropBox = this.$el.find('#systray_notif');
        dropBox.toggle();
        this._updateSystrayCheckin();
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
            .not(this.$el.find('#checkin-dropdown'))
            .each(function () {
                $(this).parent().find('.o_MessagingMenu_dropdownMenu').hide();
            });
    },

    async _updateSystrayCheckin() {
        try {
            const lateInfo = await this._rpc({
                model: 'hr.attendance',
                method: 'get_late_checkin_notification',
            });
            const count = Array.isArray(lateInfo) ? lateInfo.length : 0;
            this.$el.find('#notification_badge').text(count || 0);
            this.$el.find('.systray_notification').html(
                QWeb.render('SystrayCheckin', { late_info: lateInfo || [] })
            );
        } catch (error) {
            console.error('Error updating systray check-in:', error);
            this.$el.find('#notification_badge').text('!');
        }
    },

    async _openLeadForm(ev) {
        ev.preventDefault();
        const orderId = $(ev.currentTarget).data('order-id');

        try {
            // Mark the record as processed
            await this._rpc({
                model: 'hr.attendance',
                method: 'mark_as_processed',
                args: [[orderId]],
            });

            // Refresh the systray to hide the record
            await this._updateSystrayCheckin();

            // Optionally open the form view (remove if not needed)
            await this.do_action({
                type: 'ir.actions.act_window',
                res_model: 'hr.attendance',
                views: [[false, 'form']],
                res_id: orderId,
                target: 'current',
            });
        this.$el.find('#systray_notif').hide();
        } catch (error) {
            console.error('Error processing late check-in:', error);
            this.do_notify('Error', 'Failed to process the late check-in.');
        }
    },
});
SystrayMenu.Items.push(SystrayWidget);
export default SystrayWidget;