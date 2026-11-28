# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
import base64

class TestImportCommon(TransactionCase):
    def setUp(self):
        super(TestImportCommon, self).setUp()
        self.partner = self.env['res.partner'].create({'name': 'Test Partner'})
        self.product = self.env['product.product'].create({
            'name': 'Test Product',
            'type': 'consu',
            'default_code': 'TEST_PROD'
        })
        self.project = self.env['project.project'].create({'name': 'Test Project'})
        self.journal = self.env['account.journal'].search([('type', '=', 'bank')], limit=1)
        if not self.journal:
             self.journal = self.env['account.journal'].create({
                'name': 'Test Bank',
                'type': 'bank',
                'code': 'TBNK'
            })
        self.pos_payment_method = self.env['pos.payment.method'].create({
            'name': 'Cash',
            'journal_id': self.journal.id,
        })
        self.pos_config = self.env['pos.config'].create({
            'name': 'Test POS',
            'payment_method_ids': [(4, self.pos_payment_method.id)],
        })
        self.pos_session = self.env['pos.session'].create({
            'config_id': self.pos_config.id,
            'user_id': self.env.user.id
        })
        self.pos_session.action_pos_session_open()

    def encode_file(self, content):
        return base64.b64encode(content.encode('utf-8'))
