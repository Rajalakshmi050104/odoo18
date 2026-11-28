# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Cybrosys Technologies (odoo@cybrosys.com)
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
#############################################################################
"""Tests for the POS Greetings module (pos_order and pos_greetings models)."""

from unittest.mock import MagicMock, patch
from odoo.tests.common import TransactionCase


class TestNormalizePhone(TransactionCase):
    """Unit tests for PosOrder._normalize_phone()."""

    def setUp(self):
        super().setUp()
        self.PosOrder = self.env['pos.order']

    # ------------------------------------------------------------------ #
    #  Already-international numbers                                       #
    # ------------------------------------------------------------------ #

    def test_normalize_e164_unchanged(self):
        """A proper E.164 number is returned as-is."""
        self.assertEqual(
            self.PosOrder._normalize_phone('+14155552671'),
            '+14155552671',
        )

    def test_normalize_international_with_spaces(self):
        """Spaces in an international number are stripped."""
        self.assertEqual(
            self.PosOrder._normalize_phone('+1 415 555 2671'),
            '+14155552671',
        )

    def test_normalize_international_with_dashes(self):
        """Dashes in an international number are stripped."""
        self.assertEqual(
            self.PosOrder._normalize_phone('+44-20-7946-0958'),
            '+442079460958',
        )

    def test_normalize_international_with_parentheses(self):
        """Parentheses in an international number are stripped."""
        self.assertEqual(
            self.PosOrder._normalize_phone('+1 (415) 555-2671'),
            '+14155552671',
        )

    # ------------------------------------------------------------------ #
    #  US / Canada local formats                                           #
    # ------------------------------------------------------------------ #

    def test_normalize_10_digit_us_number(self):
        """A 10-digit US number gets the +1 country code prepended."""
        self.assertEqual(
            self.PosOrder._normalize_phone('4155552671'),
            '+14155552671',
        )

    def test_normalize_10_digit_with_formatting(self):
        """A formatted 10-digit number is normalised correctly."""
        self.assertEqual(
            self.PosOrder._normalize_phone('(415) 555-2671'),
            '+14155552671',
        )

    def test_normalize_11_digit_starting_with_1(self):
        """An 11-digit number starting with 1 gets only a '+' prepended."""
        self.assertEqual(
            self.PosOrder._normalize_phone('14155552671'),
            '+14155552671',
        )

    def test_normalize_11_digit_with_formatting(self):
        """A formatted 11-digit number starting with 1 is normalised."""
        self.assertEqual(
            self.PosOrder._normalize_phone('1-415-555-2671'),
            '+14155552671',
        )

    # ------------------------------------------------------------------ #
    #  Edge / fallback cases                                               #
    # ------------------------------------------------------------------ #

    def test_normalize_leading_trailing_whitespace(self):
        """Leading and trailing whitespace is handled gracefully."""
        self.assertEqual(
            self.PosOrder._normalize_phone('  +14155552671  '),
            '+14155552671',
        )

    def test_normalize_non_us_number_no_plus(self):
        """A non-US number without '+' gets a '+' prepended."""
        self.assertEqual(
            self.PosOrder._normalize_phone('442079460958'),
            '+442079460958',
        )

    def test_normalize_indian_number_with_plus(self):
        """An Indian E.164 number is left unchanged."""
        self.assertEqual(
            self.PosOrder._normalize_phone('+919876543210'),
            '+919876543210',
        )


class TestSyncFromUi(TransactionCase):
    """Integration-style tests for PosOrder.sync_from_ui()."""

    def _setup_config_params(self, customer_msg='1', sms_body='Thank you!',
                             auth_token='token123', account_sid='ACtest',
                             twilio_number='+15005550006'):
        """Helper: write ir.config_parameter values used by sync_from_ui."""
        params = self.env['ir.config_parameter'].sudo()
        params.set_param('pos_greetings.customer_msg', customer_msg)
        params.set_param('pos_greetings.sms_body', sms_body)
        params.set_param('pos_greetings.auth_token', auth_token)
        params.set_param('pos_greetings.account_sid', account_sid)
        params.set_param('pos_greetings.twilio_number', twilio_number)

    def _make_ui_order_payload(self, partner, session):
        """Return a minimal orders payload that sync_from_ui expects."""
        product = self.env['product.product'].search(
            [('available_in_pos', '=', True)], limit=1
        )
        if not product:
            product = self.env['product.product'].create({
                'name': 'Test Product',
                'type': 'service',
                'available_in_pos': True,
                'list_price': 10.0,
            })

        pricelist = session.config_id.pricelist_id
        return [{
            'data': {
                'name': 'Test Order',
                'amount_total': 10.0,
                'amount_tax': 0.0,
                'amount_paid': 10.0,
                'amount_return': 0.0,
                'lines': [[0, 0, {
                    'product_id': product.id,
                    'qty': 1,
                    'price_unit': 10.0,
                    'price_subtotal': 10.0,
                    'price_subtotal_incl': 10.0,
                    'discount': 0.0,
                    'tax_ids': [[6, False, []]],
                }]],
                'statement_ids': [],
                'pos_session_id': session.id,
                'pricelist_id': pricelist.id if pricelist else False,
                'partner_id': partner.id,
                'uid': 'test-uid-001',
                'sequence_number': 1,
                'creation_date': '2026-01-01 10:00:00',
                'fiscal_position_id': False,
                'server_id': False,
            },
            'id': 'test-uid-001',
            'to_invoice': False,
        }]

    def _open_pos_session(self):
        """Open and return a POS session ready for order creation."""
        config = self.env['pos.config'].create({'name': 'Test POS'})
        session = self.env['pos.session'].create({'config_id': config.id})
        session.action_pos_session_open()
        return session

    # ------------------------------------------------------------------ #
    #  Greeting record creation                                            #
    # ------------------------------------------------------------------ #

    def test_greeting_created_when_sms_enabled_and_partner_has_phone(self):
        """A pos.greetings record is created when SMS is enabled and the
        partner has a phone number."""
        partner = self.env['res.partner'].create({
            'name': 'Test Customer',
            'phone': '+14155552671',
        })
        session = self._open_pos_session()
        self._setup_config_params()

        with patch('odoo.addons.pos_greetings.models.pos_order.Client') as MockClient:
            mock_twilio = MagicMock()
            MockClient.return_value = mock_twilio

            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

        greetings = self.env['pos.greetings'].search([
            ('customer_id', '=', partner.id),
        ])
        self.assertEqual(len(greetings), 1,
                         "Expected exactly one greeting record to be created.")
        self.assertEqual(greetings.sms_body, 'Thank you!')
        self.assertEqual(greetings.to_number, '+14155552671')
        self.assertTrue(greetings.send_sms,
                        "send_sms should be True when Twilio call succeeds.")

    def test_no_greeting_when_customer_msg_disabled(self):
        """No pos.greetings record is created when customer_msg is False."""
        partner = self.env['res.partner'].create({
            'name': 'No SMS Customer',
            'phone': '+14155552671',
        })
        session = self._open_pos_session()
        self._setup_config_params(customer_msg='')  # disabled

        with patch('odoo.addons.pos_greetings.models.pos_order.Client'):
            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

        greetings = self.env['pos.greetings'].search([
            ('customer_id', '=', partner.id),
        ])
        self.assertFalse(greetings,
                         "No greeting record should be created when SMS is disabled.")

    def test_no_greeting_when_partner_has_no_phone(self):
        """No pos.greetings record is created when partner has no phone."""
        partner = self.env['res.partner'].create({
            'name': 'No Phone Customer',
        })
        session = self._open_pos_session()
        self._setup_config_params()

        with patch('odoo.addons.pos_greetings.models.pos_order.Client'):
            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

        greetings = self.env['pos.greetings'].search([
            ('customer_id', '=', partner.id),
        ])
        self.assertFalse(greetings,
                         "No greeting record should be created when partner "
                         "has no phone number.")

    # ------------------------------------------------------------------ #
    #  SMS sending behaviour                                               #
    # ------------------------------------------------------------------ #

    def test_twilio_client_called_with_correct_params(self):
        """Twilio Client.messages.create() is called with the right arguments."""
        partner = self.env['res.partner'].create({
            'name': 'Twilio Customer',
            'phone': '+14155552671',
        })
        session = self._open_pos_session()
        self._setup_config_params(
            sms_body='Welcome!',
            auth_token='mytoken',
            account_sid='ACmysid',
            twilio_number='+15005550006',
        )

        with patch('odoo.addons.pos_greetings.models.pos_order.Client') as MockClient:
            mock_messages = MagicMock()
            MockClient.return_value.messages = mock_messages

            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

            MockClient.assert_called_once_with('ACmysid', 'mytoken')
            mock_messages.create.assert_called_once_with(
                body='Welcome!',
                from_='+15005550006',
                to='+14155552671',
            )

    def test_greeting_created_even_when_twilio_raises(self):
        """pos.greetings record is still created when Twilio throws an error,
        but send_sms is marked False."""
        partner = self.env['res.partner'].create({
            'name': 'Twilio Error Customer',
            'phone': '+14155552671',
        })
        session = self._open_pos_session()
        self._setup_config_params()

        with patch('odoo.addons.pos_greetings.models.pos_order.Client') as MockClient:
            MockClient.return_value.messages.create.side_effect = Exception(
                "Twilio connection error")

            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

        greetings = self.env['pos.greetings'].search([
            ('customer_id', '=', partner.id),
        ])
        self.assertEqual(len(greetings), 1,
                         "Greeting record must be created even on SMS failure.")
        self.assertFalse(greetings.send_sms,
                         "send_sms should be False when Twilio raises.")

    # ------------------------------------------------------------------ #
    #  Greeting record field integrity                                     #
    # ------------------------------------------------------------------ #

    def test_greeting_record_fields_populated_correctly(self):
        """All fields on the pos.greetings record are set as expected."""
        partner = self.env['res.partner'].create({
            'name': 'Field Check Customer',
            'phone': '4155552671',
        })
        session = self._open_pos_session()
        self._setup_config_params(
            auth_token='tok-abc',
            twilio_number='+15005550006',
            sms_body='Hello from POS!',
        )

        with patch('odoo.addons.pos_greetings.models.pos_order.Client'):
            orders = self._make_ui_order_payload(partner, session)
            self.env['pos.order'].sync_from_ui(orders)

        greeting = self.env['pos.greetings'].search([
            ('customer_id', '=', partner.id),
        ], limit=1)
        self.assertTrue(greeting, "Greeting record should exist.")
        self.assertEqual(greeting.auth_token, 'tok-abc')
        self.assertEqual(greeting.twilio_number, '+15005550006')
        self.assertEqual(greeting.sms_body, 'Hello from POS!')
        self.assertEqual(greeting.to_number, '+14155552671',
                         "10-digit US number should be normalised to E.164.")
        self.assertEqual(greeting.session_id, session)


class TestPosGreetingsModel(TransactionCase):
    """Basic model-level tests for pos.greetings."""

    def test_create_greeting_record(self):
        """A pos.greetings record can be created with required fields."""
        partner = self.env['res.partner'].create({'name': 'Greeting Partner'})
        config = self.env['pos.config'].create({'name': 'Greeting POS'})
        session = self.env['pos.session'].create({'config_id': config.id})
        session.action_pos_session_open()

        greeting = self.env['pos.greetings'].create({
            'customer_id': partner.id,
            'sms_body': 'Thank you for your purchase!',
            'session_id': session.id,
        })
        self.assertTrue(greeting.id)
        self.assertEqual(greeting.customer_id, partner)
        self.assertFalse(greeting.send_sms,
                         "send_sms defaults to False.")

    def test_greeting_display_name_uses_order(self):
        """_rec_name is 'order_id', so the display name should reflect it."""
        greeting = self.env['pos.greetings'].create({
            'sms_body': 'Hi!',
        })
        # Without an order the display falls back to the id-based string;
        # we just verify the record is accessible via name_get.
        name_get_result = greeting.name_get()
        self.assertEqual(len(name_get_result), 1)
        self.assertEqual(name_get_result[0][0], greeting.id)