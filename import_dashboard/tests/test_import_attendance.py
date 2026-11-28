# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportAttendance(TestImportCommon):
    def test_import_attendance_csv(self):
        _logger.info("Starting test_import_attendance_csv")
        employee = self.env['hr.employee'].create({'name': 'Test Employee'})
        
        csv_content = "Employee,Check In,Check Out\nTest Employee,2026-05-16 08:00:00,2026-05-16 17:00:00"
        
        wizard = self.env['import.attendance'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_attendance()
        
        attendance = self.env['hr.attendance'].search([('employee_id', '=', employee.id)])
        self.assertTrue(attendance, "Attendance should be created")
        # Odoo stores datetimes as naive UTC in DB, and field is fields.Datetime
        # The wizard just passes the string directly for CSV
