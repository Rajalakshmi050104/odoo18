# -*- coding: utf-8 -*-
import logging
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError
from datetime import datetime, timedelta

_logger = logging.getLogger(__name__)

class TestValuationReport(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestValuationReport, cls).setUpClass()
        cls.company = cls.env.company
        cls.warehouse = cls.env['stock.warehouse'].search([('company_id', '=', cls.company.id)], limit=1)
        
        # Create a product category
        cls.category = cls.env['product.category'].create({
            'name': 'Test Category',
            'property_cost_method': 'standard',
        })
        
        # Create a product
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product',
            'type': 'consu',
            'is_storable': True,
            'categ_id': cls.category.id,
            'standard_price': 100.0,
            'default_code': 'TST-PRD',
        })
        
        # Create the wizard
        cls.wizard = cls.env['valuation.report'].create({
            'company_id': cls.company.id,
            'warehouse_ids': [(6, 0, cls.warehouse.ids)],
            'filter_by': 'product',
            'product_ids': [(6, 0, cls.product.ids)],
            'start_date': datetime.now() - timedelta(days=10),
            'end_date': datetime.now(),
            'summary': False,
        })

    def test_01_compute_warehouse(self):
        """Test onchange of company_id to compute warehouses."""
        _logger.info("Executing test_01_compute_warehouse")
        self.wizard.company_id = self.company.id
        res = self.wizard._compute_warehouse()
        self.assertTrue(self.warehouse.id in self.wizard.warehouse_ids.ids)
        self.assertIn('domain', res)
        
        # Test empty company
        self.wizard.company_id = False
        self.wizard._compute_warehouse()
        self.assertFalse(self.wizard.warehouse_ids)

    def test_02_action_btn_pdf(self):
        """Test PDF report action returns a valid report action dictionary."""
        _logger.info("Executing test_02_action_btn_pdf")
        self.wizard.company_id = self.company.id
        self.wizard._compute_warehouse()
        action = self.wizard.action_btn_pdf()
        self.assertTrue(isinstance(action, dict))
        self.assertEqual(action.get('type'), 'ir.actions.report')
        self.assertIn('data', action)

    def test_03_action_btn_xlsx_product_filter(self):
        """Test XLSX report action with product filter."""
        _logger.info("Executing test_03_action_btn_xlsx_product_filter")
        self.wizard.company_id = self.company.id
        self.wizard._compute_warehouse()
        self.wizard.filter_by = 'product'
        self.wizard.product_ids = [(6, 0, self.product.ids)]
        action = self.wizard.action_btn_xlsx()
        self.assertTrue(isinstance(action, dict))
        self.assertEqual(action.get('type'), 'ir.actions.report')
        self.assertEqual(action.get('report_type'), 'xlsx')
        
    def test_04_action_btn_xlsx_category_filter(self):
        """Test XLSX report action with category filter."""
        _logger.info("Executing test_04_action_btn_xlsx_category_filter")
        self.wizard.company_id = self.company.id
        self.wizard._compute_warehouse()
        self.wizard.filter_by = 'category'
        self.wizard.category_ids = [(6, 0, self.category.ids)]
        action = self.wizard.action_btn_xlsx()
        self.assertTrue(isinstance(action, dict))
        self.assertEqual(action.get('type'), 'ir.actions.report')
        self.assertEqual(action.get('report_type'), 'xlsx')

    def test_05_xlsx_report_validation_errors(self):
        """Test validation errors in XLSX report."""
        _logger.info("Executing test_05_xlsx_report_validation_errors")
        self.wizard.company_id = self.company.id
        self.wizard._compute_warehouse()
        
        # Test start_date > end_date
        self.wizard.start_date = datetime.now() + timedelta(days=10)
        with self.assertRaises(ValidationError):
            self.wizard.action_btn_xlsx()
            
        # Revert date
        self.wizard.start_date = datetime.now() - timedelta(days=10)
        
        # Test empty product filter
        self.wizard.filter_by = 'product'
        self.wizard.product_ids = [(5, 0, 0)]
        with self.assertRaises(ValidationError):
            self.wizard.action_btn_xlsx()
            
        # Test empty category filter
        self.wizard.filter_by = 'category'
        self.wizard.category_ids = [(5, 0, 0)]
        with self.assertRaises(ValidationError):
            self.wizard.action_btn_xlsx()
