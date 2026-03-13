# -*- coding: utf-8 -*-
from odoo import models, fields, api


class ProjectCategory(models.Model):
    _name = 'project.category'

    name = fields.Char('Name')
    active = fields.Boolean('Active', default=True)
    user_ids = fields.Many2many('res.users', string='Assignees',help="Assign users to Task's, if there is no Assignees in the Task")
    stage_ids = fields.Many2many('project.task.type', string='Stages', help="Stages for the Task's",
                                 default=lambda self: self._default_stage_ids())
    task_ids = fields.One2many('project.category.task', 'project_categ_id', 'Task')

    def _default_stage_ids(self):
        # Fetch or create stages: To Do, In Progress, Done, Cancelled
        stage_names = ['To Do', 'In Progress', 'Done', 'Cancelled']
        stages = self.env['project.task.type'].sudo().search([
            ('name', 'in', stage_names)
        ], limit=1)
        # If any stage is missing, create it
        existing_names = stages.mapped('name')
        for name in stage_names:
            if name not in existing_names:
                stages |= self.env['project.task.type'].sudo().create({
                    'name': name,
                    'description': f'{name} stage for tasks'
                })
        return stages

class ProjectCategoryTask(models.Model):
    _name = 'project.category.task'

    name = fields.Char('Name', help='Name for the Task')
    priority = fields.Selection([('0','Low'),('1','High')])
    description = fields.Char('description', help='Description for the Task')
    user_ids = fields.Many2many('res.users', string='Assignees', help='Assign Specif Users')
    project_categ_id = fields.Many2one('project.category', 'Project Category')
    stage_id = fields.Many2one('project.task.type', 'Stage', help='High priority Stage')
    time_allocate = fields.Float(string='Time Allocate')
    date_allocate = fields.Integer(string='Date Allocate')

