# -*- coding: utf-8 -*-
import logging
from odoo.tests.common import TransactionCase
from odoo.exceptions import ValidationError

_logger = logging.getLogger(__name__)

class TestStockValuation(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestStockValuation, cls).setUpClass()
        cls.company = cls.env.company
        
        # Create a product category
        cls.category = cls.env['product.category'].create({
            'name': 'Test Report Category',
            'property_cost_method': 'standard',
        })
        
        # Create a product
        cls.product = cls.env['product.product'].create({
            'name': 'Test Report Product',
            'type': 'consu',
            'is_storable': True,
            'categ_id': cls.category.id,
            'standard_price': 100.0,
            'default_code': 'REP-TST-PRD',
        })
        
        cls.report_model = cls.env['report.stock_valuation_report.report_inventory_valuation']

    def test_01_get_report_values_product(self):
        """Test _get_report_values with product filter."""
        _logger.info("Executing test_01_get_report_values_product")
        data = {
            'my_company_id': self.company.id,
            'filter_by': 'product',
            'products': [self.product.id],
            'categories': [],
            'from_date': False,
            'end_date': False,
        }
        res = self.report_model._get_report_values(doc_ids=[], data=data)
        self.assertIn('result', res)
        self.assertTrue(len(res['result']) > 0)
        self.assertEqual(res['result'][0]['product_id'], self.product.id)
        self.assertEqual(res['result'][0]['standard_price'], 100.0)

    def test_02_get_report_values_category(self):
        """Test _get_report_values with category filter."""
        _logger.info("Executing test_02_get_report_values_category")
        data = {
            'my_company_id': self.company.id,
            'filter_by': 'category',
            'products': [],
            'categories': [self.category.id],
            'from_date': False,
            'end_date': False,
        }
        res = self.report_model._get_report_values(doc_ids=[], data=data)
        self.assertIn('result', res)
        self.assertTrue(len(res['result']) > 0)
        
    def test_03_get_report_values_no_data(self):
        """Test _get_report_values when no data found."""
        _logger.info("Executing test_03_get_report_values_no_data")
        data = {
            'my_company_id': self.company.id,
            'filter_by': 'product',
            'products': [-1], # Non-existent product
            'categories': [],
            'from_date': False,
            'end_date': False,
        }
        with self.assertRaises(ValidationError):
            self.report_model._get_report_values(doc_ids=[], data=data)
            
    def test_04_get_report_values_empty_filter(self):
        """Test _get_report_values with empty filters."""
        _logger.info("Executing test_04_get_report_values_empty_filter")
        data = {
            'my_company_id': self.company.id,
            'filter_by': 'product',
            'products': [],
            'categories': [],
            'from_date': False,
            'end_date': False,
        }
        with self.assertRaises(ValidationError):
            self.report_model._get_report_values(doc_ids=[], data=data)
