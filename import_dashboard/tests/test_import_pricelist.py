# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportPricelist(TestImportCommon):
    def test_import_product_pricelist_csv(self):
        _logger.info("Starting test_import_product_pricelist_csv")
        csv_content = "Name,Product,Fixed Price\nTest Pricelist,Test Product,100"
        
        wizard = self.env['import.product.pricelist'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
            'import_product_by': 'name',
            'product_pricelist_setting': 'basic',
        })
        wizard.action_import_product_pricelist()
        
        pricelist = self.env['product.pricelist'].search([('name', '=', 'Test Pricelist')])
        self.assertTrue(pricelist, "Pricelist should be created")
        self.assertEqual(len(pricelist.item_ids), 1)
        self.assertEqual(pricelist.item_ids[0].fixed_price, 100)

    def test_import_vendor_pricelist_csv(self):
        _logger.info("Starting test_import_vendor_pricelist_csv")
        csv_content = "Vendor,Product Template,Quantity,Price\nTest Partner,Test Product,10,80"
        
        wizard = self.env['import.vendor.pricelist'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_vendor_pricelist()
        
        supplier_info = self.env['product.supplierinfo'].search([('partner_id', '=', self.partner.id), ('product_tmpl_id', '=', self.product.product_tmpl_id.id)])
        self.assertTrue(supplier_info, "Vendor Pricelist (Supplier Info) should be created")
        self.assertEqual(supplier_info.price, 80)
        self.assertEqual(supplier_info.min_qty, 10)
