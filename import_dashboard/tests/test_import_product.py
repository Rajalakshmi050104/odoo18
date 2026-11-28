# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportProduct(TestImportCommon):
    def test_import_product_template_csv(self):
        _logger.info("Starting test_import_product_template_csv")
        csv_content = "Name,Internal Reference,Sales Price,Cost,Product Type\nNew Product,NP-001,500,300,consu"
        _logger.info("Creating wizard for product import")
        wizard = self.env['import.product.template'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_product_template()
        
        product = self.env['product.template'].search([('default_code', '=', 'NP-001')])
        if product:
            _logger.info("Product created successfully: %s", product.name)
        else:
            _logger.error("Failed to create product")

        self.assertTrue(product, "Product should be created")
        self.assertEqual(product.name, 'New Product')
        self.assertEqual(product.list_price, 500.0)
        self.assertEqual(product.standard_price, 300.0)
