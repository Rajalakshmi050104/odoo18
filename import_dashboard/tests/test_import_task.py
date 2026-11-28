# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportTask(TestImportCommon):
    def test_import_task_csv(self):
        _logger.info("Starting test_import_task_csv")
        csv_content = "Project,Title,Customer,Deadline\nTest Project,Test Task 01,Test Partner,12/31/2026"
        
        wizard = self.env['import.task'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_task()
        
        task = self.env['project.task'].search([('name', '=', 'Test Task 01')])
        self.assertTrue(task, "Task should be created")
        self.assertEqual(task.project_id.id, self.project.id)
        self.assertEqual(task.partner_id.id, self.partner.id)
