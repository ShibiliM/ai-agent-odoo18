# -*- coding: utf-8 -*-
from odoo import models, fields, api
from datetime import datetime, time, timedelta
from odoo.exceptions import ValidationError


class AttendanceDGZ(models.Model):
    _inherit = 'hr.attendance'
    _description = 'Attendance DGZ'

    work_location_id = fields.Many2one('work.locations', string='Workplace Type')

    status = fields.Selection([
        ('on_time', 'On Time'),
        ('late', 'Late'),
    ], string='Status', compute='_compute_status', store=True)

    work_status = fields.Selection([
        ('completed', 'All Tasks Completed'),
        ('pending', 'Some Tasks Pending'),
        ('in_progress', 'Work In Progress'),
        ('not_started', 'Not Started')
    ], string="Work Status", required=True, default="not_started")

    @api.depends('check_in')
    def _compute_status(self):
        for record in self:
            if not record.check_in:
                record.status = False
                continue

            # Better: use employee's timezone or company's
            # Here we keep your +5:30 logic (IST)
            check_in_local = fields.Datetime.context_timestamp(record, record.check_in)
            check_in_time = check_in_local.time()

            specific_time = None
            company = record.employee_id.company_id

            if company and company.set_time:
                try:
                    hours = int(company.set_time)
                    minutes = int(round((company.set_time - hours) * 60))  # ← fixed: *60 not *100
                    specific_time = time(hours, minutes)
                except (ValueError, TypeError):
                    raise ValidationError("Invalid set_time value in company. Should be float like 9.10 or 9.30")

            if specific_time and check_in_time > specific_time:
                record.status = 'late'
            else:
                record.status = 'on_time'

    @api.model
    def create_attendance_with_location(self, employee_id, work_location_name=None):
        employee = self.env['hr.employee'].browse(employee_id)
        if not employee:
            return {'status': 'error', 'message': 'Employee not found'}

        # Look for open attendance
        attendance = self.sudo().search([
            ('employee_id', '=', employee.id),
            ('check_out', '=', False),
        ], limit=1)

        now = fields.Datetime.now()

        if attendance:
            attendance.sudo().write({'check_out': now})
            return {'status': 'checked_out', 'attendance_id': attendance.id}

        # Check-in
        if not work_location_name:
            return {'status': 'error', 'message': 'Work location required for check-in'}

        work_location = self.env['work.locations'].sudo().search([('name', '=', work_location_name)], limit=1)
        if not work_location:
            return {'status': 'error', 'message': f"Workplace '{work_location_name}' not found."}

        attendance = self.sudo().create({
            'employee_id': employee.id,
            'check_in': now,
            'work_location_id': work_location.id,
        })
        return {'status': 'checked_in', 'attendance_id': attendance.id}

    @api.model
    def auto_checkout_attendance(self):
        records_not_check_out = self.search([('check_out', '=', False)])

        current_datetime = fields.Datetime.now()

        # Convert the current datetime to the user's local timezone (using context)
        ist_datetime = fields.Datetime.context_timestamp(self, current_datetime)
        today = ist_datetime.date()

        for record in records_not_check_out:
            check_in_ist = fields.Datetime.context_timestamp(self, record.check_in)
            if check_in_ist.date() < today:
                # Auto-checkout only old records, not today's
                checkout_ist = datetime.combine(check_in_ist.date(), time(23, 59))

                # Convert back to UTC if your system stores datetimes in UTC
                checkout_utc = checkout_ist - timedelta(hours=5, minutes=30)
                record.write({'check_out': checkout_utc})

        return True