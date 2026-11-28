# -*- coding: utf-8 -*-
###############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions (odoo@cybrosys.com)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
###############################################################################
from odoo import api, fields, models


class ProjectProject(models.Model):
    """Add sequence field to show the unique sequence, prefix field to specify
    the prefix that need to show in sequence and task sequence field for task
    entry sequence."""
    _inherit = 'project.project'

    project_prefix = fields.Char(string='Prefix',
                                 help='specify the prefix of the project')
    task_sequence_id = fields.Many2one('ir.sequence',
                                       string='Task Entry Sequence',
                                       help='Create a task entry entry '
                                            'sequence for the task for each '
                                            'project')
    project_sequence = fields.Char(string='Project Sequence', readonly=True,
                                   copy=False,
                                   help='Unique sequence number of '
                                        'the project')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            prefix = vals.get('project_prefix')

            if prefix:
                sequence = self.env['ir.sequence'].search(
                    [('code', '=', 'project.project')], limit=1
                )
                if sequence:
                    sequence.prefix = f"{prefix}/"
                else:
                    self.env['ir.sequence'].create({
                        'name': 'Project Project',
                        'implementation': 'standard',
                        'code': 'project.project',
                        'prefix': f"{prefix}/"
                    })

                vals['project_sequence'] = self.env['ir.sequence'].next_by_code(
                    'project.project'
                )
            else:
                vals['project_sequence'] = False
            project_task_sequence = self.env['ir.sequence'].create({
                'name': f"Task {vals.get('name')}",
                'implementation': 'standard'
            })
            vals['task_sequence_id'] = project_task_sequence.id

        return super(ProjectProject, self).create(vals_list)

    def write(self, vals):
        """Update prefix and regenerate sequence if prefix changes."""
        if vals.get('project_prefix'):
            sequence = self.env['ir.sequence'].search([
                ('code', '=', 'project.project')
            ])
            if sequence:
                sequence.prefix = '%s/' % vals['project_prefix']
                vals['project_sequence'] = self.env['ir.sequence'].next_by_code(
                    'project.project'
                )
        result = super(ProjectProject, self).write(vals)
        if vals.get('project_prefix'):
            for project in self:
                project._update_all_task_sequences()
        return result

    def _update_all_task_sequences(self):
        """Recompute sequences for all tasks and subtasks in this project."""
        root_tasks = self.env['project.task'].search([
            ('project_id', '=', self.id),
            ('parent_id', '=', False),
        ])
        for task in root_tasks:
            task.with_context(bypass_sequence=True)._set_task_sequence()
            self._update_subtask_sequences(task)

    def _update_subtask_sequences(self, parent_task):
        """Recursively recompute sequences for all subtasks under a parent."""
        subtasks = self.env['project.task'].search([
            ('parent_id', '=', parent_task.id),
        ])
        for subtask in subtasks:
            subtask.with_context(bypass_sequence=True)._set_task_sequence()
            self._update_subtask_sequences(subtask)
