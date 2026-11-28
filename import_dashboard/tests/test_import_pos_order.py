# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportPosOrder(TestImportCommon):
    def test_import_pos_order_csv(self):
        _logger.info("Starting test_import_pos_order_csv")
        # POS import needs a session and a responsible user
        csv_content = "Order Ref,Session,Responsible,Product,Quantity,Unit Price\nPOS/001," + self.pos_session.name + "," + self.env.user.name + ",Test Product,2,50"
        
        wizard = self.env['import.pos.order'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_pos_order()
        
        pos_order = self.env['pos.order'].search([('pos_reference', '=', 'POS/001')])
        # Wait, the wizard sets 'pos_reference' to 'Receipt Number' if available, otherwise it uses 'Order Ref' for 'name'
        # In the wizard: vals['name'] = item.get('Order Ref')
        pos_order = self.env['pos.order'].search([('name', '=', 'POS/001')])
        self.assertTrue(pos_order, "POS Order should be created")
        self.assertEqual(len(pos_order.lines), 1)
        self.assertEqual(pos_order.lines[0].qty, 2)
