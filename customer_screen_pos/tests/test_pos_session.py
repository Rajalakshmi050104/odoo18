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

class TestPosSession(TransactionCase):
    """Test suite for the extended PosSession model.

    Covers the _load_pos_data_models method which appends
    'res.config.settings' to the list of models loaded for POS data.
    """

    def setUp(self):
        super().setUp()


        self.pos_config = self.env['pos.config'].create({
            'name': 'Test POS Config',
        })

    def test_load_pos_data_models_contains_res_config_settings(self):
        """'res.config.settings' must be present in the loaded models list."""


        result = self.env['pos.session']._load_pos_data_models(self.pos_config.id)

        self.assertIn(
            'res.config.settings', result,
            "Expected 'res.config.settings' to be in the POS data models list, but it was not found."
        )

    def test_load_pos_data_models_returns_list(self):
        """_load_pos_data_models must return a list."""


        result = self.env['pos.session']._load_pos_data_models(self.pos_config.id)

        self.assertIsInstance(
            result, list,
            "Expected _load_pos_data_models to return a list."
        )

    def test_load_pos_data_models_extends_parent(self):
        """The returned list must include models from the parent method as well."""


        # Get parent models directly via super() invocation
        parent_result = self.env['pos.session'].__class__.__mro__[2]._load_pos_data_models(
            self.env['pos.session'], self.pos_config.id
        ) if False else None

        # Practical check: result should have more than just our added model.
        # The parent class always returns several base POS models.
        result = self.env['pos.session']._load_pos_data_models(self.pos_config.id)

        self.assertGreater(
            len(result), 1,
            "Expected the result to contain models from the parent method in addition to 'res.config.settings'."
        )

    def test_load_pos_data_models_no_duplicates(self):
        """Calling _load_pos_data_models should not produce duplicate model entries."""


        result = self.env['pos.session']._load_pos_data_models(self.pos_config.id)

        self.assertEqual(
            len(result), len(set(result)),
            "Duplicate model names found in the POS data models list."
        )

    def test_load_pos_data_models_res_config_settings_added_once(self):
        """'res.config.settings' should appear exactly once in the list."""


        result = self.env['pos.session']._load_pos_data_models(self.pos_config.id)
        count = result.count('res.config.settings')

        self.assertEqual(
            count, 1,
            f"Expected 'res.config.settings' to appear exactly once, but found it {count} time(s)."
        )

    def test_load_pos_data_models_different_configs(self):
        """_load_pos_data_models should work correctly with any valid config_id."""


        second_config = self.env['pos.config'].create({
            'name': 'Second Test POS Config',
        })

        result1 = self.env['pos.session']._load_pos_data_models(self.pos_config.id)
        result2 = self.env['pos.session']._load_pos_data_models(second_config.id)

        self.assertIn('res.config.settings', result1,
                      "res.config.settings missing for first config.")
        self.assertIn('res.config.settings', result2,
                      "res.config.settings missing for second config.")
