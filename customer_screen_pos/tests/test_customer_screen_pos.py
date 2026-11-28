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
import json
from odoo.tests import HttpCase, tagged

@tagged('post_install', '-at_install')
class TestCustomerReviewController(HttpCase):

    def setUp(self):
        super().setUp()

        self.partner = self.env['res.partner'].create({
            'name': 'Test Customer',
        })

        self.pos_config = self.env['pos.config'].create({
            'name': 'Test POS',
        })

        self.pos_session = self.env['pos.session'].create({
            'config_id': self.pos_config.id,
            'user_id': self.env.user.id,
        })

        self.pos_order = self.env['pos.order'].create({
            'name': 'POS/001',
            'pos_reference': 'POS/001',
            'partner_id': self.partner.id,
            'session_id': self.pos_session.id,
            'config_id': self.pos_config.id,
            'amount_tax': 0.0,
            'amount_total': 100.0,
            'amount_paid': 100.0,
            'amount_return': 0.0,
        })

    def test_add_my_review(self):
        """Test the JSON-RPC route to add a review template context."""

        admin_user = self.env.ref('base.user_admin')
        self.authenticate(admin_user.login, admin_user.login)

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "orderlinelist": [{
                    'name': 'Test Product',
                    'session': self.pos_session.id,
                    'partner_id': self.partner.id,
                    'order_name': self.pos_order.name,
                    'qty': 1,
                    'price': 10
                }],
                "total": 10
            },
            "id": 1
        }
        response = self.url_open(
            '/add/my/review',
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        self.assertEqual(response.status_code, 200)

    def test_customer_review_create(self):
        """Test creating a new customer review via controller."""

        admin_user = self.env.ref('base.user_admin')
        self.authenticate(admin_user.login, admin_user.login)

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "review_text": "Good Service",
                "review_star": "star5",
                "session": self.pos_session.id,
                "partner_id": self.partner.id,
                "order_name": self.pos_order.name,
            },
            "id": 1
        }
        response = self.url_open(
            '/customer/review',
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        self.assertEqual(response.status_code, 200)

        # Check the JSON response contains success
        res_data = response.json()
        self.assertIn('result', res_data)
        self.assertTrue(res_data['result'].get('success'))

        # Invalidate cache so we fetch fresh values from the DB
        self.pos_order.invalidate_recordset()

        # Check that the review record was created
        review = self.env['pos.order.review'].search([
            ('pos_order_ref', '=', self.pos_order.name)
        ], limit=1)
        self.assertTrue(review)
        self.assertEqual(review.review_text, "Good Service")
        self.assertEqual(review.review_star, "star5")

        # Check that the pos.order was updated
        self.assertEqual(self.pos_order.rating, '5')
        self.assertEqual(self.pos_order.rating_text, 'Good Service')

    def test_customer_review_update(self):
        """Test updating an existing customer review via controller."""

        admin_user = self.env.ref('base.user_admin')
        self.authenticate(admin_user.login, admin_user.login)

        # Create initial review
        review = self.env['pos.order.review'].create({
            'review_text': 'Average',
            'review_star': 'star3',
            'pos_session': self.pos_session.id,
            'partner': self.partner.id,
            'pos_order_ref': self.pos_order.name,
        })

        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "review_text": "Awesome!",
                "review_star": "star5",
                "session": self.pos_session.id,
                "partner_id": self.partner.id,
                "order_name": self.pos_order.name,
            },
            "id": 1
        }
        response = self.url_open(
            '/customer/review',
            data=json.dumps(payload),
            headers={'Content-Type': 'application/json'}
        )
        self.assertEqual(response.status_code, 200)

        # Check the JSON response contains success
        res_data = response.json()
        self.assertIn('result', res_data)
        self.assertTrue(res_data['result'].get('success'))

        # Fetch fresh values from DB
        review.invalidate_recordset()
        self.pos_order.invalidate_recordset()

        # Check that the review was updated
        self.assertEqual(review.review_text, "Awesome!")
        self.assertEqual(review.review_star, "star5")

        # Check that the pos.order was updated
        self.assertEqual(self.pos_order.rating, '5')
        self.assertEqual(self.pos_order.rating_text, 'Awesome!')

    def test_customer_screen_pos(self):
        """Test visiting the customer screen pos page."""

        admin_user = self.env.ref('base.user_admin')
        self.authenticate(admin_user.login, admin_user.login)

        response = self.url_open('/customer/screen/')
        self.assertEqual(response.status_code, 200)