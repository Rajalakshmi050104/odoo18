# -*- coding: utf-8 -*-
###############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU AFFERO
#    GENERAL PUBLIC LICENSE (AGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU AFFERO GENERAL PUBLIC LICENSE (AGPL v3) for more details.
#
#    You should have received a copy of the GNU AFFERO GENERAL PUBLIC LICENSE
#    (AGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
###############################################################################
from odoo.tests.common import TransactionCase

class TestResConfigSettingsAdditional(TransactionCase):

    def setUp(self):
        super().setUp()


        self.pos_config = self.env['pos.config'].create({
            'name': 'Settings POS Config',
            'allow_customer_screen': True,
            'allow_product_click': False,
        })


    def test_related_fields_values(self):
        """Validate related field values from pos.config."""


        settings = self.env['res.config.settings'].create({
            'pos_config_id': self.pos_config.id,
        })



        self.assertTrue(settings.allow_customer_screen)
        self.assertFalse(settings.allow_product_click)

    def test_load_pos_data_fields_length(self):
        """Validate returned field count."""


        result = self.env['res.config.settings']._load_pos_data_fields(
            self.pos_config.id
        )

        self.assertEqual(len(result), 2)

    def test_load_pos_data_fields_type(self):
        """Validate return type from _load_pos_data_fields."""


        result = self.env['res.config.settings']._load_pos_data_fields(
            self.pos_config.id
        )



        self.assertIsInstance(result, list)
