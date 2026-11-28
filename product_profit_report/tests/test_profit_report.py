# -*- coding: utf-8 -*-
###############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Mruthul (odoo@cybrosys.com)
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
from odoo.tests import common
from odoo import fields

class TestProductProfitReport(common.TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestProductProfitReport, cls).setUpClass()

        # Fix database inconsistency: base_unit_count required in DB but missing in Python model
        cls.env.cr.execute("SELECT column_name FROM information_schema.columns "
                           "WHERE table_name='product_template' AND column_name='base_unit_count'")
        if cls.env.cr.fetchone():
            cls.env.cr.execute("ALTER TABLE product_template ALTER COLUMN base_unit_count DROP NOT NULL")
            cls.env.cr.execute("ALTER TABLE product_product ALTER COLUMN base_unit_count DROP NOT NULL")
        
        # Create a category
        cls.category = cls.env['product.category'].create({
            'name': 'Test Category'
        })
        
        # Create a product
        cls.product = cls.env['product.product'].create({
            'name': 'Test Product',
            'type': 'consu',
            'categ_id': cls.category.id,
            'standard_price': 50.0,
            'lst_price': 100.0,
        })
        
        # Create a partner
        cls.partner = cls.env['res.partner'].create({
            'name': 'Test Partner'
        })
        
        # Find necessary accounts
        cls.receivable_account = cls.env['account.account'].search([
            ('account_type', '=', 'asset_receivable')], limit=1)
        cls.income_account = cls.env['account.account'].search([
            ('account_type', '=', 'income')], limit=1)

    def test_01_profit_report_basic(self):
        """Test profit report with basic standard price"""
        # Create an invoice
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [
                (0, 0, {
                    'product_id': self.product.id,
                    'quantity': 2,
                    'price_unit': 120.0,
                    'account_id': self.income_account.id,
                })
            ]
        })
        invoice.action_post()
        
        # Setup the wizard
        wizard = self.env['profit.product'].create({
            'from_date': fields.Date.today(),
            'to_date': fields.Date.today(),
            'categ_id': self.category.id,
            'company_id': self.env.company.id,
        })
        
        # Manually trigger the onchange to populate product_product_ids
        wizard._onchange_categ_id()
        
        # Call the report generation logic
        report_model = self.env['report.product_profit_report.product_profit_report']
        data = wizard.read([])[0]
        report_values = report_model.generate_report_values(data)
        
        # Verify calculations
        # Sales: 2 * 120 = 240
        # Expense: 2 * 50 = 100 (standard_price)
        # Profit: 240 - 100 = 140
        
        groups = report_values.get('groups', {})
        self.assertIn(self.product.id, groups, "Product should be in report groups")
        stats = groups[self.product.id]
        
        self.assertEqual(stats['qty'], 2, "Report quantity should be 2")
        self.assertEqual(stats['sales'], 240.0, "Report sales should be 240.0")
        self.assertEqual(stats['expense'], 100.0, "Report expense should be 100.0")
        self.assertEqual(stats['profit'], 140.0, "Report profit should be 140.0")

    def test_02_profit_report_with_history(self):
        """Test profit report using price history instead of standard price"""
        # Create price history
        self.env['price.history'].create({
            'product_id': self.product.id,
            'cost': 60.0,
            'datetime': fields.Datetime.now(),
            'company_id': self.env.company.id,
        })
        
        # Create an invoice
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [
                (0, 0, {
                    'product_id': self.product.id,
                    'quantity': 3,
                    'price_unit': 150.0,
                    'account_id': self.income_account.id,
                })
            ]
        })
        invoice.action_post()
        
        # Setup wizard
        wizard = self.env['profit.product'].create({
            'from_date': fields.Date.today(),
            'to_date': fields.Date.today(),
            'categ_id': self.category.id,
            'company_id': self.env.company.id,
        })
        wizard._onchange_categ_id()
        
        report_model = self.env['report.product_profit_report.product_profit_report']
        data = wizard.read([])[0]
        report_values = report_model.generate_report_values(data)
        
        # Verify calculations
        # Sales: 3 * 150 = 450
        # Expense: 3 * 60 = 180 (from price.history)
        # Profit: 450 - 180 = 270
        
        groups = report_values.get('groups', {})
        stats = groups[self.product.id]
        
        self.assertEqual(stats['qty'], 3)
        self.assertEqual(stats['sales'], 450.0)
        self.assertEqual(stats['expense'], 180.0)
        self.assertEqual(stats['profit'], 270.0)

    def test_03_profit_report_refund(self):
        """Test profit report with customer refund (out_refund)"""
        # Create a credit note (refund)
        refund = self.env['account.move'].create({
            'move_type': 'out_refund',
            'partner_id': self.partner.id,
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [
                (0, 0, {
                    'product_id': self.product.id,
                    'quantity': 1,
                    'price_unit': 100.0,
                    'account_id': self.income_account.id,
                })
            ]
        })
        refund.action_post()
        
        # Setup wizard
        wizard = self.env['profit.product'].create({
            'from_date': fields.Date.today(),
            'to_date': fields.Date.today(),
            'categ_id': self.category.id,
            'company_id': self.env.company.id,
        })
        wizard._onchange_categ_id()
        
        report_model = self.env['report.product_profit_report.product_profit_report']
        data = wizard.read([])[0]
        report_values = report_model.generate_report_values(data)
        
        # Verify calculations (should be negative because it's a refund)
        # Sales: -1 * 100 = -100
        # Expense: -1 * 50 = -50
        # Profit: -100 - (-50) = -50
        
        groups = report_values.get('groups', {})
        stats = groups[self.product.id]
        
        self.assertEqual(stats['qty'], -1)
        self.assertEqual(stats['sales'], -100.0)
        self.assertEqual(stats['expense'], -50.0)
        self.assertEqual(stats['profit'], -50.0)
