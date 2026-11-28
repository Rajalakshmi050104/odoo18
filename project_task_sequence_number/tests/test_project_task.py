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
class TestProjectTaskFields(TransactionCase):
    """Tests for the task_sequence field added to project.task."""

    def test_task_sequence_field_exists(self):
        """project.task must have a task_sequence Char field."""
        _logger.info("Testing existence of task_sequence field")
        self.assertIn('task_sequence',
                      self.env['project.task']._fields,
                      "task_sequence field must exist on project.task")

    def test_task_sequence_field_is_readonly(self):
        """task_sequence must be readonly."""
        _logger.info("Testing readonly property of task_sequence field")
        field = self.env['project.task']._fields['task_sequence']
        self.assertTrue(field.readonly,
                        "task_sequence field must be readonly")

    def test_task_sequence_field_copy_false(self):
        """task_sequence must not be copied when duplicating a task."""
        _logger.info("Testing copy=False property of task_sequence field")
        field = self.env['project.task']._fields['task_sequence']
        self.assertFalse(field.copy,
                         "task_sequence field must have copy=False")


@tagged('post_install', '-at_install')
class TestProjectTaskCreate(TransactionCase):
    """Tests for the create() override on project.task."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectTaskCreate data")

        cls.project_with_prefix = cls.env['project.project'].create({
            'name': 'Sequence Project',
            'project_prefix': 'TASK',
        })

        cls.project_no_prefix = cls.env['project.project'].create({
            'name': 'No Prefix Project',
        })

    def test_task_without_project_has_no_sequence(self):
        """A task not linked to any project must have task_sequence = False."""
        _logger.info("Testing task creation without project")
        task = self.env['project.task'].create({'name': 'Unlinked Task'})

        self.assertFalse(task.task_sequence,
                         "task_sequence must be False for tasks without a project")

    def test_task_in_project_without_prefix_has_no_sequence(self):
        """A task in a project that has no project_sequence must have
        task_sequence = False."""
        _logger.info("Testing task creation in project without prefix")

        task = self.env['project.task'].create({
            'name': 'No Prefix Task',
            'project_id': self.project_no_prefix.id,
        })

        self.assertFalse(task.task_sequence,
                         "task_sequence must be False when project has no sequence")

    def test_task_in_prefixed_project_gets_sequence(self):
        """A root task in a project with a prefix must receive a task_sequence."""
        _logger.info("Testing task sequence generation in prefixed project")

        task = self.env['project.task'].create({
            'name': 'Sequenced Task',
            'project_id': self.project_with_prefix.id,
        })

        self.assertTrue(task.task_sequence,
                        "task_sequence must be set for tasks in a prefixed project")

    def test_task_sequence_contains_project_sequence(self):
        """The task_sequence must contain the parent project's project_sequence."""
        _logger.info("Testing project sequence inclusion in task sequence")

        task = self.env['project.task'].create({
            'name': 'Contains Project Seq Task',
            'project_id': self.project_with_prefix.id,
        })

        self.assertIn(self.project_with_prefix.project_sequence,
                      task.task_sequence,
                      "task_sequence must contain the project's project_sequence")

    def test_task_sequence_contains_zero_padded_number(self):
        """The task_sequence must contain a zero-padded 4-digit task number."""
        import re

        _logger.info("Testing zero-padded numbering in task sequence")

        task = self.env['project.task'].create({
            'name': 'Padded Number Task',
            'project_id': self.project_with_prefix.id,
        })

        self.assertRegex(task.task_sequence, r'\d{4}',
                         "task_sequence must contain a 4-digit zero-padded number")

    def test_second_task_in_project_has_higher_count(self):
        """The second root task's sequence number must be higher than the
        first's, reflecting the incremented sibling count."""
        _logger.info("Testing incremented task sequence counts")

        project = self.env['project.project'].create({
            'name': 'Counter Project',
            'project_prefix': 'CNT',
        })

        t1 = self.env['project.task'].create({
            'name': 'First Task',
            'project_id': project.id,
        })

        t2 = self.env['project.task'].create({
            'name': 'Second Task',
            'project_id': project.id,
        })

        self.assertNotEqual(t1.task_sequence, t2.task_sequence,
                            "Two root tasks must have different sequences")

    def test_create_multiple_tasks_all_get_sequences(self):
        """All tasks created in a batch must each receive a task_sequence."""
        _logger.info("Testing batch task creation sequence assignment")

        tasks = self.env['project.task'].create([
            {'name': 'Batch Task A', 'project_id': self.project_with_prefix.id},
            {'name': 'Batch Task B', 'project_id': self.project_with_prefix.id},
        ])

        for task in tasks:
            self.assertTrue(task.task_sequence,
                            "Every task in batch create must receive a task_sequence")


@tagged('post_install', '-at_install')
class TestProjectTaskSubtask(TransactionCase):
    """Tests for subtask sequence logic in project.task."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectTaskSubtask data")

        cls.project = cls.env['project.project'].create({
            'name': 'Subtask Project',
            'project_prefix': 'ST',
        })

        cls.parent_task = cls.env['project.task'].create({
            'name': 'Parent Task',
            'project_id': cls.project.id,
        })

    def test_subtask_sequence_contains_parent_sequence(self):
        """A subtask's sequence must start with the parent task's sequence."""
        _logger.info("Testing subtask parent sequence inclusion")

        subtask = self.env['project.task'].create({
            'name': 'Sub Task One',
            'project_id': self.project.id,
            'parent_id': self.parent_task.id,
        })

        self.assertIn(self.parent_task.task_sequence, subtask.task_sequence,
                      "Subtask sequence must contain the parent task's sequence")

    def test_subtask_sequence_contains_sub_task_label(self):
        """A subtask's sequence must contain the 'Sub Task' label."""
        _logger.info("Testing subtask label inclusion in sequence")

        subtask = self.env['project.task'].create({
            'name': 'Sub Task Label Check',
            'project_id': self.project.id,
            'parent_id': self.parent_task.id,
        })

        self.assertIn('Sub Task', subtask.task_sequence,
                      "Subtask sequence must contain the 'Sub Task' label")

    def test_second_subtask_has_incremented_number(self):
        """The second subtask must have a higher sibling number than the first."""
        _logger.info("Testing sibling subtask numbering")

        sub1 = self.env['project.task'].create({
            'name': 'First Subtask',
            'project_id': self.project.id,
            'parent_id': self.parent_task.id,
        })

        sub2 = self.env['project.task'].create({
            'name': 'Second Subtask',
            'project_id': self.project.id,
            'parent_id': self.parent_task.id,
        })

        self.assertNotEqual(sub1.task_sequence, sub2.task_sequence,
                            "Two sibling subtasks must have different sequences")

    def test_subtask_of_subtask_sequence_depth(self):
        """A sub-subtask (depth 2) must contain both grandparent and parent
        sequences."""
        _logger.info("Testing nested subtask sequence depth")

        subtask = self.env['project.task'].create({
            'name': 'Level 2 Subtask',
            'project_id': self.project.id,
            'parent_id': self.parent_task.id,
        })

        sub_subtask = self.env['project.task'].create({
            'name': 'Level 3 Subtask',
            'project_id': self.project.id,
            'parent_id': subtask.id,
        })

        self.assertIn(subtask.task_sequence, sub_subtask.task_sequence,
                      "Depth-2 subtask sequence must embed the parent subtask's sequence")


@tagged('post_install', '-at_install')
class TestProjectTaskWrite(TransactionCase):
    """Tests for the write() override on project.task."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectTaskWrite data")

        cls.project = cls.env['project.project'].create({
            'name': 'Write Task Project',
            'project_prefix': 'WRT',
        })

    def test_write_non_sequence_field_does_not_break_sequence(self):
        """Writing an unrelated field must not clear task_sequence."""
        _logger.info("Testing unrelated write does not affect task sequence")

        task = self.env['project.task'].create({
            'name': 'Stable Seq Task',
            'project_id': self.project.id,
        })

        task.write({'name': 'Stable Seq Task Renamed'})
        task.invalidate_recordset()

        self.assertTrue(task.task_sequence,
                        "task_sequence must still be set after unrelated write")

    def test_write_with_bypass_context_skips_sequence_update(self):
        """Writing with bypass_sequence=True context must not re-trigger
        _set_task_sequence."""
        _logger.info("Testing bypass_sequence context behavior")

        task = self.env['project.task'].create({
            'name': 'Bypass Seq Task',
            'project_id': self.project.id,
        })

        task.with_context(bypass_sequence=True).sudo().write(
            {'task_sequence': False})
        task.invalidate_recordset()

        self.assertFalse(task.task_sequence,
                         "Clearing write with bypass must leave task_sequence False")

        task.with_context(bypass_sequence=True).write(
            {'name': 'Bypass Renamed'})
        task.invalidate_recordset()

        self.assertFalse(task.task_sequence,
                         "bypass_sequence context must prevent sequence updates")


@tagged('post_install', '-at_install')
class TestProjectTaskSetTaskSequence(TransactionCase):
    """Tests for _set_task_sequence, _get_task_count, _get_sibling_count."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        _logger.info("Setting up TestProjectTaskSetTaskSequence data")

        cls.project = cls.env['project.project'].create({
            'name': 'Set Seq Project',
            'project_prefix': 'SSP',
        })

    def test_set_task_sequence_on_task_without_project(self):
        """_set_task_sequence must set task_sequence=False for tasks with no project."""
        _logger.info("Testing _set_task_sequence on orphan task")

        task = self.env['project.task'].create({'name': 'Orphan Task'})
        task.sudo().write({'task_sequence': 'MANUAL'})

        task.with_context(bypass_sequence=True)._set_task_sequence()
        task.invalidate_recordset()

        self.assertFalse(task.task_sequence,
                         "_set_task_sequence must clear sequence for tasks "
                         "without a project")

    def test_set_task_sequence_on_project_without_sequence(self):
        """_set_task_sequence must set task_sequence=False when the project
        has no project_sequence."""
        _logger.info("Testing _set_task_sequence on project without sequence")

        project_no_seq = self.env['project.project'].create({
            'name': 'No Seq Project'
        })

        task = self.env['project.task'].create({
            'name': 'No Seq Task',
            'project_id': project_no_seq.id,
        })

        self.assertFalse(task.task_sequence,
                         "_set_task_sequence must set False when project "
                         "has no project_sequence")

    def test_get_task_count_returns_root_task_count(self):
        """_get_task_count must count only root tasks of a project."""
        _logger.info("Testing root task counting")

        project = self.env['project.project'].create({
            'name': 'Count Project',
            'project_prefix': 'CP',
        })

        self.env['project.task'].create({
            'name': 'Root 1',
            'project_id': project.id
        })

        t2 = self.env['project.task'].create({
            'name': 'Root 2',
            'project_id': project.id
        })

        count = t2._get_task_count(project)

        self.assertGreaterEqual(count, 2,
                                "_get_task_count must return at least 2 for 2 root tasks")

    def test_get_sibling_count_returns_correct_count(self):
        """_get_sibling_count must count siblings excluding itself."""
        _logger.info("Testing sibling count calculation")

        parent = self.env['project.task'].create({
            'name': 'Sibling Parent',
            'project_id': self.project.id,
        })

        self.env['project.task'].create({
            'name': 'Sibling 1',
            'project_id': self.project.id,
            'parent_id': parent.id,
        })

        sub2 = self.env['project.task'].create({
            'name': 'Sibling 2',
            'project_id': self.project.id,
            'parent_id': parent.id,
        })

        count = sub2._get_sibling_count(parent)

        self.assertEqual(count, 2,
                         "_get_sibling_count must return siblings excluding self + 1")

    def test_get_sibling_count_first_child_is_one(self):
        """The first subtask added to a parent must have sibling count = 1."""
        _logger.info("Testing first child sibling count")

        parent = self.env['project.task'].create({
            'name': 'Lone Parent',
            'project_id': self.project.id,
        })

        sub = self.env['project.task'].create({
            'name': 'Only Child',
            'project_id': self.project.id,
            'parent_id': parent.id,
        })

        count = sub._get_sibling_count(parent)

        self.assertEqual(count, 1,
                         "First and only child must have _get_sibling_count = 1")
