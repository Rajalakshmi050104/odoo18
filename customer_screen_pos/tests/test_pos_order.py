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

class TestPosOrder(TransactionCase):

    def setUp(self):
        super().setUp()


        self.partner = self.env['res.partner'].create({
            'name': 'Customer A'
        })

        self.pos_config = self.env['pos.config'].create({
            'name': 'POS Config A',
        })

        self.pos_session = self.env['pos.session'].create({
            'config_id': self.pos_config.id,
        })

        self.pos_order = self.env['pos.order'].create({
            'name': 'Order A',
            'pos_reference': 'ORDER/A',
            'partner_id': self.partner.id,
            'session_id': self.pos_session.id,
            'config_id': self.pos_config.id,
            'amount_tax': 0.0,
            'amount_total': 100.0,
            'amount_paid': 100.0,
            'amount_return': 0.0,
        })



    def test_write_updates_rating_for_star3(self):
        """Check rating update for star3 review."""


        self.env['pos.order.review'].create({
            'review_text': 'Average Service',
            'review_star': 'star3',
            'pos_session': self.pos_session.id,
            'partner': self.partner.id,
            'pos_order_ref': self.pos_order.pos_reference,
        })


        self.pos_order.write({'amount_paid': 100.0})



        self.assertEqual(self.pos_order.rating, '3')
        self.assertEqual(self.pos_order.rating_text, 'Average Service')

    def test_write_updates_rating_for_star1(self):
        """Check rating update for star1 review."""


        self.env['pos.order.review'].create({
            'review_text': 'Bad Service',
            'review_star': 'star1',
            'pos_session': self.pos_session.id,
            'partner': self.partner.id,
            'pos_order_ref': self.pos_order.pos_reference,
        })

        self.pos_order.write({'amount_total': 120.0})



        self.assertEqual(self.pos_order.rating, '1')
        self.assertEqual(self.pos_order.rating_text, 'Bad Service')

    def test_write_keeps_existing_rating_without_matching_review(self):
        """Ensure rating is unchanged when no matching review exists."""

        old_rating = self.pos_order.rating

        self.env['pos.order.review'].create({
            'review_text': 'Other Order Review',
            'review_star': 'star5',
            'pos_session': self.pos_session.id,
            'partner': self.partner.id,
            'pos_order_ref': 'OTHER/ORDER',
        })


        self.pos_order.write({'amount_tax': 10.0})

        self.assertEqual(self.pos_order.rating, old_rating)