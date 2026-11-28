# -*- coding: utf-8 -*-
import logging
from .common import TestImportCommon

_logger = logging.getLogger(__name__)

class TestImportPartner(TestImportCommon):
    def test_import_partner_csv(self):
        _logger.info("Starting test_import_partner_csv")
        csv_content = "Name,Email,Phone,Is company? (y/n)\nImported Partner,imported@example.com,987654321,y"
        _logger.info("Creating wizard for partner import (create)")
        wizard = self.env['import.partner'].create({
            'file_type': 'csv',
            'method': 'create',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_partner()
        
        partner = self.env['res.partner'].search([('name', '=', 'Imported Partner')])
        if partner:
            _logger.info("Partner created successfully: %s", partner.name)
        else:
            _logger.error("Failed to create partner")

        self.assertTrue(partner, "Partner should be created")
        self.assertEqual(partner.email, 'imported@example.com')
        self.assertEqual(partner.phone, '987654321')
        self.assertEqual(partner.company_type, 'company')

    def test_import_partner_update(self):
        _logger.info("Starting test_import_partner_update")
        # Existing partner from setUp is self.partner ('Test Partner')
        csv_content = "Name,Email,Phone\nTest Partner,updated@example.com,111222333"
        _logger.info("Creating wizard for partner import (update)")
        wizard = self.env['import.partner'].create({
            'file_type': 'csv',
            'method': 'create_update',
            'update_by': 'name',
            'file_upload': self.encode_file(csv_content),
        })
        wizard.action_import_partner()
        
        if self.partner.email == 'updated@example.com':
            _logger.info("Partner updated successfully: %s", self.partner.name)
        else:
            _logger.error("Failed to update partner")

        self.assertEqual(self.partner.email, 'updated@example.com')
        self.assertEqual(self.partner.phone, '111222333')
