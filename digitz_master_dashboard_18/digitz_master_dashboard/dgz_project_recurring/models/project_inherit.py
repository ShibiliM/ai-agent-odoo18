from odoo import fields,models,api,_
from dateutil.relativedelta import relativedelta
import logging

_logger = logging.getLogger(__name__)
from odoo.exceptions import ValidationError

class ProjectInherit(models.Model):
    _inherit = 'project.project'

    recursion = fields.Boolean(string='Recursion Needed')
    recursion_period = fields.Date(string='Recursion End Date')
    # date_start = fields.Datetime('Planned Date')
    next_recurrence_time = fields.Date(string='Next Recurrence Date', readonly=True)

    @api.constrains('recursion', 'recursion_period')
    def _check_recursion_period(self):
        """Validate recursion settings."""
        for record in self:
            if record.recursion:
                if not record.recursion_period:
                    raise ValidationError("Recursion End Date is required when Recursion Needed is enabled.")
                if record.recursion_period <= fields.Date.today():
                    raise ValidationError("Recursion End Date must be in the future.")

    def _create_recurring_project(self):
        """Create recurring projects based on date_start intervals."""
        now = fields.Date.today()
        interval = relativedelta(months=1)

        # Find projects eligible for recurrence
        recurring_projects = self.search([
            ('recursion', '=', True),
            ('recursion_period', '>=', now),
            ('date_start', '!=', False),
        ])


        for project in recurring_projects:
            # Convert date_start to datetime (assuming start of day if date only)
            start_time = project.date_start
            if not start_time:
                _logger.warning("Skipping project %s: Invalid date_start", project.name)
                continue

            # Initialize next_recurrence_time if not set
            if not project.next_recurrence_time:
                project.next_recurrence_time = start_time + interval
                _logger.info("Initialized next_recurrence_time for %s to %s", project.name,
                             project.next_recurrence_time)

            # Check if it's time to create a copy
            next_time = project.next_recurrence_time
            if next_time > project.recursion_period:
                _logger.info("Skipping %s: next recurrence date %s exceeds recursion end date %s",
                             project.name, next_time, project.recursion_period)
                continue
            if next_time == now:
                # Create new project
                new_project = project.copy(default={
                    'name': project.name,
                    'date': fields.Date.today(),
                    'date_start': fields.Date.today(),
                    'recursion': False,
                    'last_update_status': 'to_define',
                })

                # Update next_recurrence_time (next 10-minute interval)
                project.next_recurrence_time = fields.Date.to_string(next_time + interval)
