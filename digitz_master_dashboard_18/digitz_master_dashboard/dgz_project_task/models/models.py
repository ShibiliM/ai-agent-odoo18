from odoo import models, fields, api
from datetime import datetime, timedelta
from odoo.exceptions import AccessError


from datetime import date


class ProjectTask(models.Model):
    _inherit = 'project.task'
    _order = 'deadline_color_order, date_deadline desc'  # Set default sorting based on the color order and date_deadline



    department_name = fields.Char(
        string='Department',  # Display as 'Department' in the UI
        # store=True,
        compute='_compute_department_name',
    )
    # store = True

    deadline_color = fields.Selection([
        ('red', 'Overdue'),
        ('yellow', 'Near Deadline'),
        ('green', 'Completed'),
        ('grey', 'Pending'),
        ('none', 'None'),
    ], string='Deadline Status', compute='_compute_deadline_color', store=True)

    deadline_color_order = fields.Integer(string='Deadline Color Order', compute='_compute_deadline_color_order',
                                          store=True)


    tag_ids = fields.Many2many('project.tags', 'project_task_tag_rel', 'task_id', 'tag_id', string='Tags',
                               compute='_compute_tag_ids')

    @api.model
    def create(self, vals):
        user = self.env.user

        # Allow only if user is in 'Leader: All Task'
        if not user.has_group('project.group_project_manager'):
            raise AccessError("Only Admin are allowed to create tasks.")

        return super().create(vals)

    @api.depends('project_id')
    def _compute_tag_ids(self):
        for task in self:
            if task.project_id:
                task.tag_ids = task.project_id.sudo().tag_ids or self.env['project.tags']
            else:
                task.tag_ids = self.env['project.tags']

    @api.depends('stage_id', 'project_id.stage_id', 'date_deadline')
    def _compute_deadline_color(self):
        for task in self:
            # Skip tasks that don't have a project or stage
            if not task.project_id or not task.project_id.stage_id:
                task.deadline_color = 'none'  # Or any other default behavior
                continue

            # Skip tasks that belong to canceled projects
            if task.project_id.stage_id and task.project_id.stage_id.name.lower() == 'cancelled':
                task.deadline_color = 'none'  # Or any other default behavior
                continue

            # If stage is "Done", set the color to green
            if task.stage_id.name and task.stage_id.name.lower() == 'done':
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in ['cancelled',
                                                                                                   'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'green'
            elif task.stage_id.name and task.stage_id.name.lower() in ['cancelled', 'canceled']:
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in ['cancelled',
                                                                                                   'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'grey'
            # If the task is overdue (red)
            elif task.date_deadline and task.date_deadline < fields.Date.today():
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in ['done'
                    'cancelled', 'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'red'
            elif task.date_deadline and task.date_deadline <= fields.Date.today() + timedelta(days=5):
                print("Task %s: Within 5 days (%s <= %s)", task.name, task.date_deadline,
                             fields.Date.today() + timedelta(days=5))
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in [
                    'cancelled', 'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'yellow'
                    # If the deadline is more than 5 but less than or equal to 15 days ahead (grey)
            elif task.date_deadline and task.date_deadline > fields.Date.today() + timedelta(
                    days=5) and task.date_deadline <= fields.Date.today() + timedelta(days=15):
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in [
                    'cancelled',
                    'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'grey'
                    # If the deadline is more than 15 days away (grey)
            elif task.date_deadline and task.date_deadline > fields.Date.today() + timedelta(days=15):
                if task.project_id and task.project_id.stage_id and task.project_id.stage_id.name.lower() in [
                    'cancelled',
                    'canceled', 'hold']:
                    task.deadline_color = 'none'
                else:
                    task.deadline_color = 'grey'


    @api.depends('deadline_color')
    def _compute_deadline_color_order(self):

        for task in self:
            if task.deadline_color == 'red':
                task.deadline_color_order = 1  # Overdue tasks come first
            elif task.deadline_color == 'yellow':
                task.deadline_color_order = 2  # Tasks near deadline
            elif task.deadline_color == 'grey':
                task.deadline_color_order = 3  # Tasks with more time remaining
            elif task.deadline_color == 'green':
                task.deadline_color_order = 4  # Completed tasks come last
            elif task.deadline_color == 'none':
                task.deadline_color_order = 5 #none

        tasks = self.env['project.task'].sudo().search([])

        # Check if any task is overdue and not already red
        overdue_exists = any(
            task.date_deadline and task.date_deadline < date.today() and task.deadline_color != 'red'
            for task in tasks
        )

        if overdue_exists:
            # Do something — e.g., update colors
            overdue_tasks = tasks.filtered(
                lambda t: t.date_deadline and t.date_deadline < date.today() and
                          t.deadline_color != 'red' and
                          t.stage_id and t.stage_id.name.lower() not in ['done', 'cancelled', 'canceled', 'hold']
            )
            overdue_tasks.write({'deadline_color': 'red'})

        done_exists = any(
            task.stage_id and task.stage_id.name.lower() == 'done' and task.deadline_color != 'green'
            for task in tasks
        )

        if done_exists:
            done_tasks = tasks.filtered(
                lambda t: t.stage_id and t.stage_id.name.lower() == 'done' and t.deadline_color != 'green'
            )
            done_tasks.write({'deadline_color': 'green'})

    @api.depends('project_id')
    def _compute_department_name(self):
        for task in self:
            # If there are tags in the project, join their names into a string
            if task.project_id.tag_ids:
                task.department_name = ', '.join(tag.name for tag in task.project_id.tag_ids)
            else:
                task.department_name = False  # No tags, so no department name

    tag_names = fields.Char(string="Tags", compute="_compute_tag_names", store=True)

    @api.depends('tag_ids')
    def _compute_tag_names(self):
        for rec in self:
            if rec.tag_ids:
                rec.tag_names = ', '.join(rec.tag_ids.mapped('name'))
            else:
                rec.tag_names = ''














