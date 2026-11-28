# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportPayment(TestImportCommon):
    def test_import_payment_csv(self):
        _logger.info("Starting test_import_payment_csv")
        csv_content = "Amount,Date,Journal,Customer/Vendor,Payment Type,Number\n1000,2026-05-16," + self.journal.name + ",Test Partner,Receive,PAY/001"
        
        wizard = self.env['import.payment'].create({
            'file_type': 'csv',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_payment()
        
        payment = self.env['account.payment'].search([('name', '=', 'PAY/001')])
        self.assertTrue(payment, "Payment should be created")
        self.assertEqual(payment.amount, 1000)
        self.assertEqual(payment.partner_id.id, self.partner.id)
        self.assertEqual(payment.payment_type, 'inbound')
