# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportSaleOrder(TestImportCommon):
    def test_import_sale_order_csv(self):
        _logger.info("Starting test_import_sale_order_csv")
        csv_content = "Customer,Order Reference,Product,Quantity,Unit Price\nTest Partner,SO-TEST-01,Test Product,5,200"
        _logger.info("Creating wizard for sale order import")
        wizard = self.env['import.sale.order'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
            'order_number': 'from_file',
            'import_product_by': 'name',
        })
        wizard.action_import_sale_order()
        
        sale_order = self.env['sale.order'].search([('name', '=', 'SO-TEST-01')])
        if sale_order:
            _logger.info("Sale Order created successfully: %s", sale_order.name)
        else:
            _logger.error("Failed to create sale order")

        self.assertTrue(sale_order, "Sale Order should be created")
        self.assertEqual(sale_order.partner_id.id, self.partner.id)
        self.assertEqual(len(sale_order.order_line), 1)
        self.assertEqual(sale_order.order_line[0].product_id.id, self.product.id)
        self.assertEqual(sale_order.order_line[0].product_uom_qty, 5)
        self.assertEqual(sale_order.order_line[0].price_unit, 200)
