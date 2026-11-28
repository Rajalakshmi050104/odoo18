# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportInvoice(TestImportCommon):
    def test_import_invoice_csv(self):
        _logger.info("Starting test_import_invoice_csv")
        
        # Using headers that match HEADER_MAP in import_invoice.py
        csv_content = "Partner,Number,Product,Quantity,Price\nTest Partner,INV-TEST-01,Test Product,10,150"
        
        _logger.info("Creating wizard with CSV content")
        wizard = self.env['import.invoice'].create({
            'file_type': 'csv',
            'file': self.encode_file(csv_content),
            'type': 'out_invoice',
            'order_number': 'from_file',
            'import_product_by': 'name',
        })
        
        _logger.info("Executing action_import_invoice")
        wizard.action_import_invoice()
        
        invoice = self.env['account.move'].search([('name', '=', 'INV-TEST-01')])
        
        if invoice:
            _logger.info("Invoice created successfully: %s", invoice.name)
        else:
            _logger.error("Failed to create invoice")

        self.assertTrue(invoice, "Invoice should be created")
        self.assertEqual(invoice.partner_id.id, self.partner.id)
        self.assertEqual(len(invoice.invoice_line_ids), 1)
        self.assertEqual(invoice.invoice_line_ids[0].product_id.id, self.product.id)
        self.assertEqual(invoice.invoice_line_ids[0].quantity, 10)
        self.assertEqual(invoice.invoice_line_ids[0].price_unit, 150)
        
        _logger.info("Test completed successfully")
