from odoo import models ,fields,api,_
from datetime import date,datetime
import logging

_logger = logging.getLogger(__name__)



class ProjectTask(models.Model):
    _inherit = "project.task"


    sequence_number=fields.Char('Task Number', readonly=True, copy=False, default=lambda self: _('New'))
    done_by = fields.Many2one('res.users', string='Done By')
    done_date=fields.Datetime(string='Done Date',readonly=False)
    plain_deadline = fields.Datetime(
        related='date_deadline',
        store=True
    )
    is_stage_done = fields.Boolean(compute='_compute_is_stage_done',string='Stage done')
    # team_lead=fields.Char(string='Team Lead',compute='_compute_team_lead')
    team_lead = fields.Many2one(
        'res.users',
        string="Team Lead",
        related='project_id.team_lead',
        store=True,
        readonly=True
    )
    leader_can_change = fields.Boolean(
        string="Can Change",
        compute="_compute_leader_can_change",
        store=False
    )
    days_difference = fields.Char(string="Days Difference", compute='_compute_day_difference', store=True)
    category_id = fields.Many2one(
        'project.category',
        string='Category',
        compute='_compute_category_id',
        store=True,
        readonly=False

    )

    @api.depends('project_id')
    def _compute_category_id(self):
        for task in self:
            task.category_id = task.project_id.category_id

    @api.depends('stage_id')
    def _compute_is_stage_done(self):
        for rec in self:
            rec.is_stage_done = rec.stage_id and rec.stage_id.name and rec.stage_id.name.lower() == 'done'

    @api.depends('date_deadline', 'done_date')
    def _compute_day_difference(self):
        for rec in self:
            if rec.date_deadline and rec.done_date:
                deadline = rec.date_deadline
                done_date = rec.done_date

                if isinstance(deadline, datetime):
                    deadline = deadline.date()
                if isinstance(done_date, datetime):
                    done_date = done_date.date()

                delta = (deadline - done_date).days

                if delta > 0:
                    rec.days_difference = f"{delta} day{'s' if delta != 1 else ''} before"
                elif delta < 0:
                    rec.days_difference = f"{abs(delta)} day{'s' if delta != -1 else ''} after"
                else:
                    rec.days_difference = "On time"
            else:
                rec.days_difference = "N/A"

    def _compute_leader_can_change(self):
        for record in self:
            current_user = self.env.user

            # Ensure task_id exists before accessing project_id or team_lead
            if record.project_id and record.project_id.team_lead:
                # Compare user IDs, not records
                record.leader_can_change = record.project_id.team_lead.id == current_user.id
            else:
                record.leader_can_change = False
    # stage_inv=fields.Char(string="stage")

    # @api.onchange('stage_id')
    # def done_time_and_date(self):
    #     if self.stage_id.name.lower() == 'done':
    #         self.done_date = fields.Datetime.now()
    #     else:
    #         self.done_date = ''

    @api.onchange('stage_id')
    def done_time_and_date(self):
        if self.stage_id and self.stage_id.name and self.stage_id.name.lower() == 'done':
            self.done_date = fields.Datetime.now()
            self.done_by = self.env.user.id
        else:
            self.done_date = None


    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get('sequence_number') or vals['sequence_number'] == _('New'):
                vals['sequence_number'] = self.env['ir.sequence'].next_by_code('increment_sequence') or _('New')
        return super().create(vals_list)

    def name_get(self):
        result = []
        for task in self:
            name = f"[{task.sequence_number}] {task.name}" if task.sequence_number else task.name
            result.append((task.id, name))
        return result


class AccountAnalyticLine(models.Model):
    _inherit = 'account.analytic.line'

    to_approved = fields.Boolean(string="Approved", default=False)
    user_can_approve = fields.Boolean(
        string="Can Approve",
        compute="_compute_user_can_approve",
        store=False
    )
    team_lead_id = fields.Many2one(
        'res.users',
        string="Team Lead",
        compute="_compute_team_lead",
        store=True
    )
    lead_can_approve = fields.Boolean(
        string="Can Approve",
        compute="_compute_lead_can_approve",
        store=False
    )

    @api.depends('task_id.project_id.team_lead')
    def _compute_team_lead(self):
        """Fetch Team Lead from related project.task."""
        for record in self:
            record.team_lead_id = record.task_id.project_id.team_lead.id if record.task_id and record.task_id.project_id else False

    def _compute_user_can_approve(self):
        for record in self:
            current_user = self.env.user

            # Ensure task_id exists before accessing project_id or team_lead
            if record.task_id and record.task_id.project_id and record.task_id.project_id.team_lead:

                # Compare user IDs, not records
                record.user_can_approve = record.task_id.project_id.team_lead.id == current_user.id
            else:
                record.user_can_approve = False  # Default to False if no valid task/project/team_lead

    @api.depends('team_lead_id')
    def _compute_lead_can_approve(self):
        """Check if the logged-in user is the Team Lead of the project."""
        for record in self:
            current_user = self.env.user
            record.lead_can_approve = record.team_lead_id.id == current_user.id



class ProjectUpdates(models.Model):
    _inherit = 'project.project'

    def assign_default_category_and_stages_to_projects(self):
        """Assign default category and stages to projects without them."""
        # Assign stages to projects without type_ids based on their category
        full_projects = self.env['project.project'].sudo().search([])
        for rec in full_projects:
            existing_category = rec.category_id
            if not rec.type_ids and existing_category:
                # Only assign shared stages
                shared_stages = existing_category.stage_ids.filtered(lambda s: not s.user_id)
                if shared_stages:
                    rec.type_ids = shared_stages
                    _logger.info(f"Assigned shared stages {shared_stages.mapped('name')} to project {rec.name}")
                else:
                    _logger.warning(f"No shared stages in category {existing_category.name} for project {rec.name}")

        # Find projects without a category
        projects = self.env['project.project'].sudo().search([('category_id', '=', False)])

        # Get or create shared stages
        # stage_to_do = self.env['project.task.type'].search([('name', '=', 'To Do'), ('user_id', '=', False)], limit=1)
        # if not stage_to_do:
        stage_to_do = self.env['project.task.type'].sudo().create({'name': 'To Do'})
        # stage_done = self.env['project.task.type'].search([('name', '=', 'Done'), ('user_id', '=', False)], limit=1)
        # if not stage_done:
        stage_done = self.env['project.task.type'].sudo().create({'name': 'Done'})
        # stage_canceled = self.env['project.task.type'].search([('name', '=', 'Canceled'), ('user_id', '=', False)],                                                     limit=1)
        # if not stage_canceled:
        stage_canceled = self.env['project.task.type'].sudo().create({'name': 'Canceled'})

        _logger.info(
            f"Shared stages assigned: To Do={stage_to_do.id}, Done={stage_done.id}, Canceled={stage_canceled.id}")

        if stage_to_do and stage_done and stage_canceled:
            # Reuse or create Default Category with shared stages only
            existing_category = self.env['project.category'].search([('name', '=', 'Default Category')], limit=1)
            # shared_stage_ids = [stage_to_do.id, stage_done.id, stage_canceled.id]
            shared_stage_ids = [9, 10, 12, 11]

            if not existing_category:
                existing_category = self.env['project.category'].create({
                    'name': 'Default Category',
                    'stage_ids': [(6, 0, shared_stage_ids)]
                })
            else:
                # Remove any user-specific stages from Default Category
                existing_category.stage_ids = [(6, 0, shared_stage_ids)]

            # Assign category to uncategorized projects
            for rec in projects:
                rec.category_id = existing_category.id
                if not rec.type_ids:
                    rec.type_ids = [(6, 0, shared_stage_ids)]
                    _logger.info(f"Assigned Default Category and stages to project {rec.name}")







