# -*- coding: utf-8 -*-
import logging
from odoo.tests.common import HttpCase
import json

_logger = logging.getLogger(__name__)

class TestStockValuationReportController(HttpCase):

    def test_01_get_report_xlsx(self):
        """Test the XLSX report controller route."""
        _logger.info("Executing test_01_get_report_xlsx")
        # Force the admin password so we can authenticate reliably
        user_admin = self.env.ref('base.user_admin')
        user_admin.write({'password': 'test_password'})
        self.authenticate(user_admin.login, 'test_password')
        
        # Provide the data dictionary expected by the get_xlsx_report method
        options = {
            'summary': True,
            'from_date': False,
            'end_date': False,
            'my_company': 'Test Company',
            'warehouse': 'Test WH',
            'currency': 'USD',
            'excel_result': [
                {
                    'name': 'Test Product',
                    'category': 'Test Category',
                    'beginning': 10,
                    'internal': 10,
                    'received_qty': 0,
                    'sale_qty': 0,
                    'adjustment': 0,
                    'valuation': 1000
                }
            ]
        }
        
        response = self.url_open(
            '/xlsx_reports',
            data={
                'model': 'valuation.report',
                'options': json.dumps(options),
                'output_format': 'xlsx',
                'report_name': 'Test_Report',
            }
        )
        
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('Content-Type'), 'application/vnd.ms-excel')
