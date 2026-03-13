from odoo import models, fields, api, exceptions


class InheritHrEmployee(models.Model):
    _inherit = 'hr.employee'

    def action_emp_feedback(self):
        user_name = self.env.user
        record = self.search([('job_id', '!=', False)])

        for rec in record:
            if user_name.id == rec.user_id.id:
                return {
                    'type': 'ir.actions.act_window',
                    'res_model': 'employee.feedback',
                    'name': 'feedback_details',
                    'domain': [('employee_id', '=', self.id)],
                    'view_mode': 'tree,form',
                    'target': 'current',
                }

class FeedbackNew(models.Model):
    _name = 'employee.feedback'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    employee_id = fields.Many2one('hr.employee', tracking=True)
    project_name = fields.Many2one('project.project', string='Project Name', tracking=True)
    project_sub_task = fields.Many2one('project.task', string='Project Task', tracking=True)
    feedback_rating = fields.Selection([('medium', 'Medium'), ('average', 'Average'), ('good', 'Good')
                                           , ('excellent', 'Excellent')], tracking=True)
    feedback_description = fields.Text(string='FeedBack', tracking=True)
    feedback_type = fields.Selection([
        ('positive', 'Positive'),
        ('negative', 'Negative')
    ], string="Feedback Type", required=True, tracking=True)
    given_by = fields.Many2one('res.users', string="Given By", default=lambda self: self.env.user, readonly=True,
                               tracking=True)
    date = fields.Date(string="Feedback Date", default=fields.Date.today(), tracking=True)


class InheritHrLeave(models.Model):
    _inherit = 'hr.leave'

    complimentary_boolean = fields.Boolean(
        string='Complimentary Leave',
        default=False,
        help="Indicates if this is a complimentary leave.",
        groups="dgz_emp_feedback.hr_complimentary"  # Restrict access to HR group
    )
    complimentary_reason = fields.Char(string='Complimentary Reason',groups="dgz_emp_feedback.hr_complimentary")

    # @api.constrains('complimentary_boolean')
    # def _check_complimentary_access(self):
    #     """Restrict modification of complimentary_boolean to HR users."""
    #     if not self.env.user.has_group('dgz_emp_feedback.hr_complimentary'):
    #         raise exceptions.ValidationError(
    #             "Only Human Resource users can modify the 'Complimentary Leave' field."
    #         )
