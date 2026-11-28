# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportBom(TestImportCommon):
    def test_import_bom_csv(self):
        _logger.info("Starting test_import_bom_csv")
        # BOM import expects Product name and Components name
        # We need another product for the component
        component = self.env['product.product'].create({
            'name': 'Component Product',
            'type': 'consu',
            'default_code': 'COMP_01'
        })
        
        csv_content = "Product,Quantity,Components,BoM Lines/Quantity\nTest Product,1,Component Product,5"
        
        wizard = self.env['import.bill.of.material'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
            'bom_type': 'manufacture_this_product',
            'bom_component': 'add',
        })
        wizard.action_import_bom()
        
        bom = self.env['mrp.bom'].search([('product_tmpl_id', '=', self.product.product_tmpl_id.id)])
        self.assertTrue(bom, "BOM should be created")
        self.assertEqual(len(bom.bom_line_ids), 1)
        self.assertEqual(bom.bom_line_ids[0].product_id.id, component.id)
        self.assertEqual(bom.bom_line_ids[0].product_qty, 5)
