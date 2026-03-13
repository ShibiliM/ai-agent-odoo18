# -*- coding: utf-8 -*-

from odoo import models, fields, api
from datetime import timedelta
import logging

_logger = logging.getLogger(__name__)

class ProjectUpdates(models.Model):
    _inherit = 'project.project'

    category_id = fields.Many2one('project.category', 'Category',
                                  default=lambda self: self._default_category(), required=True)
    team_lead = fields.Many2one('res.users','Team Lead', required=True)
    days_left = fields.Integer(string='Days Left',compute='get_days')

    def _default_category(self):
        if not self.env.registry.ready:
            return False

        category = self.env['project.category'].search(
            [('name', '=', 'Default Category')], limit=1
        )
        return category.id if category else False

    @api.model_create_multi
    def create(self, values):
        result = super(ProjectUpdates, self).create(values)
        if result.category_id:
            # if result.category_id.active and result.category_id.task_ids:
            if result.category_id.active:
                if result.category_id.stage_ids:
                    for stage in result.category_id.stage_ids:
                        stage.write({'project_ids': [(4, result.id)]})
                if result.category_id.task_ids:
                    for rec in reversed(result.category_id.task_ids):
                        if rec.user_ids:
                            user_ids = rec.user_ids.ids
                        elif result.category_id.user_ids:
                            user_ids = result.category_id.user_ids.ids
                        else:
                            user_ids = False
                        if rec.stage_id:
                            stage_id = rec.stage_id.id
                        elif result.category_id.stage_ids:
                            stage_id = result.category_id.stage_ids.ids[0]
                        else:
                            stage_id = False

                        today_date = fields.Date.today()
                        date_allocate_days = rec.date_allocate or 0
                        final_deadline = today_date + timedelta(days=date_allocate_days)

                        # time = rec.time_allocate
                        time = round(rec.time_allocate, 2)

                        task_dict = {'name': rec.name, 'description': rec.description, 'project_id': result.id,
                                     'date_deadline': final_deadline, 'planned_hours': time,
                                     'user_ids': user_ids, 'stage_id': stage_id,
                                     'priority': '1' if rec.priority == '1' else '0'}
                        self.env['project.task'].sudo().create(task_dict)
        # except Exception:
        #     pass
        return result


    @api.depends('date_start','date')
    def get_days(self):
        today_date = fields.Date.today()
        for i in self:
            if i.date:
                i.days_left = (i.date - today_date).days
                i.days_left = max(i.days_left, 0)  # Ensure days_left is non-negative
            else:
                i.days_left = 0



class ProjectTask(models.Model):
    _inherit = 'project.task'

    create_date = fields.Date(string='create date')
    # date_deadline = fields.Date(string='Deadline', index=True, copy=False, tracking=True, task_dependency_tracking=True)


class AAccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    date = fields.Datetime(
        string='Date',
        required=True,
        index=True,
        default=fields.Datetime.now
    )

    @api.model
    def default_get(self, fields_list):
        res = super(AAccountAnalyticLine, self).default_get(fields_list)
        if 'date' in fields_list:
            _logger.info("Timesheet default date: %s, context: %s, user_tz: %s",
                         res.get('date'), self._context, self.env.user.tz)
        return res


