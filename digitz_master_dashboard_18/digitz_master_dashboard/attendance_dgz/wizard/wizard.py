from odoo import models, fields, api

class HrAttendanceWizard(models.TransientModel):
    _name = 'hr.attendance.wizard'
    _description = 'Attendance Confirmation Wizard'

    work_location_id = fields.Many2one('work.locations', string="Workplace Type", required=True)
    employee_id = fields.Many2one('hr.employee', string="Employee", required=True)

    def action_confirm_attendance(self):
        active_id = self.env.context.get('active_id')
        if active_id:
            attendance = self.env['hr.attendance'].browse(active_id)
            attendance.write({'work_location_id': self.work_location_id.id})
        return {'type': 'ir.actions.act_window_close'}



class HrCheckOutWizard(models.TransientModel):
    _name = 'hr.checkout.wizard'
    _description = 'Checkout Confirmation Wizard'

    work_status = fields.Selection([
        ('completed', 'All Tasks Completed'),
        ('pending', 'Some Tasks Pending'),
        ('in_progress', 'Work In Progress'),
        ('not_started', 'Not Started')
    ], string="Work Status", required=True, default="completed")

    def action_confirm_checkout(self):
        active_id = self.env.context.get('active_id')
        if active_id:
            # Use sudo() to bypass record rules and access control
            attendance = self.env['hr.attendance'].browse(active_id).sudo()
            attendance.write({
                'work_status': self.work_status,
                'check_out': fields.Datetime.now(),
            })
        return {'type': 'ir.actions.act_window_close'}

