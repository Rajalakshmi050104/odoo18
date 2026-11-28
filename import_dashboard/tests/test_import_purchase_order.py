# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportPurchaseOrder(TestImportCommon):
    def test_import_purchase_order_csv(self):
        _logger.info("Starting test_import_purchase_order_csv")
        csv_content = "Vendor,Order Reference,Product,Quantity,Unit Price\nTest Partner,PO-TEST-01,Test Product,10,150"
        
        wizard = self.env['import.purchase.order'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
            'order_number': 'from_file',
            'import_product_by': 'name',
        })
        wizard.action_import_purchase_order()
        
        purchase_order = self.env['purchase.order'].search([('name', '=', 'PO-TEST-01')])
        self.assertTrue(purchase_order, "Purchase Order should be created")
        self.assertEqual(purchase_order.partner_id.id, self.partner.id)
        self.assertEqual(len(purchase_order.order_line), 1)
        self.assertEqual(purchase_order.order_line[0].product_qty, 10)
        self.assertEqual(purchase_order.order_line[0].price_unit, 150)
