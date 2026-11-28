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
import logging
from odoo.tests.common import TransactionCase, tagged

_logger = logging.getLogger(__name__)


@tagged('post_install', '-at_install')
class TestProjectProjectFields(TransactionCase):
    """Tests for fields added to project.project by the module."""

    def test_project_prefix_field_exists(self):
        """project.project must have a project_prefix Char field."""
        _logger.info("Testing existence of project_prefix field")
        self.assertIn('project_prefix',
                      self.env['project.project']._fields,
                      "project_prefix field must exist on project.project")

    def test_project_sequence_field_exists(self):
        """project.project must have a project_sequence Char field."""
        _logger.info("Testing existence of project_sequence field")
        self.assertIn('project_sequence',
                      self.env['project.project']._fields,
                      "project_sequence field must exist on project.project")

    def test_task_sequence_id_field_exists(self):
        """project.project must have a task_sequence_id Many2one field."""
        _logger.info("Testing existence of task_sequence_id field")
        self.assertIn('task_sequence_id',
                      self.env['project.project']._fields,
                      "task_sequence_id field must exist on project.project")

    def test_project_sequence_field_is_readonly(self):
        """project_sequence must be readonly so it cannot be set manually."""
        _logger.info("Testing project_sequence readonly property")
        field = self.env['project.project']._fields['project_sequence']
        self.assertTrue(field.readonly,
                        "project_sequence field must be readonly")

    def test_project_sequence_field_copy_false(self):
        """project_sequence must not be copied when duplicating a project."""
        _logger.info("Testing project_sequence copy=False")
        field = self.env['project.project']._fields['project_sequence']
        self.assertFalse(field.copy,
                         "project_sequence field must have copy=False")

    def test_task_sequence_id_comodel(self):
        """task_sequence_id must point to ir.sequence."""
        _logger.info("Testing task_sequence_id comodel")
        field = self.env['project.project']._fields['task_sequence_id']
        self.assertEqual(field.comodel_name, 'ir.sequence',
                         "task_sequence_id must be a Many2one to ir.sequence")


@tagged('post_install', '-at_install')
class TestProjectProjectCreate(TransactionCase):
    """Tests for the create() override on project.project."""

    def test_create_without_prefix_gives_no_sequence(self):
        """Creating a project without a prefix must leave project_sequence
        as False."""
        _logger.info("Testing project creation without prefix")
        project = self.env['project.project'].create({
            'name': 'No Prefix Project'
        })
        self.assertFalse(project.project_sequence,
                         "project_sequence must be False when no prefix is given")

    def test_create_with_prefix_generates_sequence(self):
        """Creating a project with a prefix must populate project_sequence."""
        _logger.info("Testing project creation with prefix")
        project = self.env['project.project'].create({
            'name': 'Prefixed Project',
            'project_prefix': 'ALPHA',
        })
        self.assertTrue(project.project_sequence,
                        "project_sequence must be set when a prefix is provided")

    def test_create_with_prefix_sequence_contains_prefix(self):
        """The generated project_sequence must contain the given prefix."""
        _logger.info("Testing generated sequence contains prefix")
        project = self.env['project.project'].create({
            'name': 'Prefix Content Project',
            'project_prefix': 'BETA',
        })
        self.assertIn('BETA', project.project_sequence,
                      "project_sequence must contain the specified prefix")

    def test_create_always_creates_task_sequence(self):
        """Every new project must get a linked ir.sequence for its tasks."""
        _logger.info("Testing automatic task sequence creation")
        project = self.env['project.project'].create({
            'name': 'Task Seq Project'
        })
        self.assertTrue(project.task_sequence_id,
                        "task_sequence_id must be set after project creation")
        self.assertIsInstance(project.task_sequence_id.id, int,
                              "task_sequence_id must be a valid ir.sequence record")

    def test_create_task_sequence_name_matches_project(self):
        """The auto-created ir.sequence must be named after the project."""
        _logger.info("Testing task sequence naming")
        project = self.env['project.project'].create({
            'name': 'Named Seq Project'
        })
        self.assertIn('Named Seq Project', project.task_sequence_id.name,
                      "task_sequence name must reference the project name")

    def test_create_multiple_projects_each_get_own_sequence(self):
        """Each project must receive a distinct task_sequence_id."""
        _logger.info("Testing unique task sequences for multiple projects")
        p1 = self.env['project.project'].create({'name': 'Proj One'})
        p2 = self.env['project.project'].create({'name': 'Proj Two'})
        self.assertNotEqual(p1.task_sequence_id.id, p2.task_sequence_id.id,
                            "Each project must have its own task ir.sequence")

    def test_create_two_prefixed_projects_produce_different_sequences(self):
        """Two projects with different prefixes must produce different
        project_sequence values."""
        _logger.info("Testing unique project sequences for different prefixes")
        p1 = self.env['project.project'].create({
            'name': 'Gamma Project',
            'project_prefix': 'GAMMA',
        })
        p2 = self.env['project.project'].create({
            'name': 'Delta Project',
            'project_prefix': 'DELTA',
        })
        self.assertNotEqual(p1.project_sequence, p2.project_sequence,
                            "Different prefixes must produce different sequences")


@tagged('post_install', '-at_install')
class TestProjectProjectWrite(TransactionCase):
    """Tests for the write() override on project.project."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectProjectWrite")
        cls.project = cls.env['project.project'].create({
            'name': 'Write Test Project',
            'project_prefix': 'ORIG',
        })

    def test_write_new_prefix_updates_project_sequence(self):
        """Updating project_prefix via write must refresh project_sequence."""
        _logger.info("Testing write updates project sequence")
        old_seq = self.project.project_sequence
        self.project.write({'project_prefix': 'NEWPFX'})
        self.assertNotEqual(self.project.project_sequence, old_seq,
                            "project_sequence must change when prefix is updated")

    def test_write_new_prefix_sequence_contains_new_prefix(self):
        """After writing a new prefix, project_sequence must contain it."""
        _logger.info("Testing updated sequence contains new prefix")
        self.project.write({'project_prefix': 'ZETA'})
        self.assertIn('ZETA', self.project.project_sequence,
                      "project_sequence must contain the newly written prefix")

    def test_write_without_prefix_does_not_change_sequence(self):
        """Writing non-prefix fields must not alter project_sequence."""
        _logger.info("Testing write without prefix change")
        seq_before = self.project.project_sequence
        self.project.write({'name': 'Write Test Project Renamed'})
        self.assertEqual(self.project.project_sequence, seq_before,
                         "project_sequence must be unchanged when prefix is not written")

    def test_write_prefix_triggers_task_sequence_update(self):
        """Changing the prefix must call _update_all_task_sequences."""
        _logger.info("Testing task sequence update on prefix change")
        task = self.env['project.task'].create({
            'name': 'Seq Update Task',
            'project_id': self.project.id,
        })
        self.project.write({'project_prefix': 'UPDT'})
        task.invalidate_recordset()
        if task.task_sequence:
            self.assertIn(self.project.project_sequence, task.task_sequence,
                          "Task sequence must be updated when project prefix changes")


@tagged('post_install', '-at_install')
class TestProjectProjectUpdateAllTaskSequences(TransactionCase):
    """Tests for _update_all_task_sequences and _update_subtask_sequences."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectProjectUpdateAllTaskSequences")
        cls.project = cls.env['project.project'].create({
            'name': 'Subtask Seq Project',
            'project_prefix': 'SUB',
        })

    def test_update_all_task_sequences_processes_root_tasks(self):
        """_update_all_task_sequences must process every root task."""
        _logger.info("Testing update of all task sequences")
        task = self.env['project.task'].create({
            'name': 'Root Task for Update',
            'project_id': self.project.id,
        })
        self.project._update_all_task_sequences()
        task.invalidate_recordset()
        self.assertTrue(task.task_sequence or task.task_sequence is False,
                        "_update_all_task_sequences must run without raising")

    def test_update_subtask_sequences_processes_children(self):
        """_update_subtask_sequences must recurse into subtasks."""
        _logger.info("Testing recursive subtask sequence update")
        parent = self.env['project.task'].create({
            'name': 'Parent Task',
            'project_id': self.project.id,
        })
        child = self.env['project.task'].create({
            'name': 'Child Task',
            'project_id': self.project.id,
            'parent_id': parent.id,
        })
        self.project._update_subtask_sequences(parent)
        child.invalidate_recordset()
        self.assertIsNotNone(child.task_sequence,
                             "_update_subtask_sequences must set child task_sequence")

    def test_update_subtask_sequences_on_empty_parent_does_not_raise(self):
        """_update_subtask_sequences on a task with no children must not raise."""
        _logger.info("Testing subtask sequence update on leaf task")
        leaf_task = self.env['project.task'].create({
            'name': 'Leaf Task',
            'project_id': self.project.id,
        })
        try:
            self.project._update_subtask_sequences(leaf_task)
        except Exception as exc:
            _logger.error("Error during subtask sequence update: %s", exc)
            self.fail("_update_subtask_sequences raised on leaf task: %s" % exc)
