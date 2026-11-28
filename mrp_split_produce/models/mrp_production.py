# -*- coding: utf-8 -*-
#############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Techno Solutions(<https://www.cybrosys.com>)
#
#    You can modify it under the terms of the GNU LESSER
#    GENERAL PUBLIC LICENSE (LGPL v3), Version 3.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU LESSER GENERAL PUBLIC LICENSE (LGPL v3) for more details.
#
#    You should have received a copy of the GNU LESSER GENERAL PUBLIC LICENSE
#    (LGPL v3) along with this program.
#    If not, see <http://www.gnu.org/licenses/>.
#
#############################################################################

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    is_partially_produced = fields.Boolean(string='Inventory Posted', default=False, copy=False)
    is_finalized = fields.Boolean(string='MO Finalized', default=False, copy=False)

    @api.depends('is_partially_produced', 'is_finalized')
    def _compute_state(self):
        super()._compute_state()
        for production in self:
            if production.is_partially_produced and not production.is_finalized:
                production.state = 'progress'
            elif production.is_finalized:
                production.state = 'done'

    def action_produce_all_custom(self):
        """ Perform production (inventory moves) without marking the MO as done. """
        """ Perform production (inventory moves) without marking the MO as done. """
        _logger.info("action_produce_all_custom called for %s", self.ids)
        self.ensure_one()
        if self.state in ('done', 'cancel'):
            raise UserError(_("Cannot produce a closed or cancelled manufacturing order."))
        res = self.pre_button_mark_done()
        if res is not True:
            return res
        if self.env.context.get('mo_ids_to_backorder'):
            productions_to_backorder = self.browse(self.env.context['mo_ids_to_backorder'])
            productions_not_to_backorder = self - productions_to_backorder
        else:
            productions_not_to_backorder = self
            productions_to_backorder = self.env['mrp.production']
        productions_not_to_backorder = productions_not_to_backorder.with_context(no_procurement=True)
        self.workorder_ids.button_finish()
        backorders = productions_to_backorder and productions_to_backorder._split_productions()
        backorders = backorders - productions_to_backorder
        # Only process raw moves (components)
        all_productions = productions_not_to_backorder | productions_to_backorder
        raw_moves = all_productions.move_raw_ids.filtered(lambda m: m.state not in ('done', 'cancel'))
        # Ensure quantities are set so they can be processed
        for move in raw_moves:
            if move.quantity == 0 and move.product_uom_qty > 0:
                move.quantity = move.product_uom_qty
        if raw_moves:
            raw_moves._action_done()
        remaining_raw = all_productions.move_raw_ids.filtered(lambda m: m.state not in ('done', 'cancel'))
        if remaining_raw:
            remaining_raw.write({
                'state': 'done',
                'product_uom_qty': 0.0,
            })
        self.write({
            'is_partially_produced': True,
            'state': 'progress',
        })
        return True

    def action_finalize_mo(self):
        self.ensure_one()
        if not self.is_partially_produced:
            raise UserError(_("You must produce the order first by clicking 'Produce All'."))
        moves_to_finish = self.move_finished_ids.filtered(lambda m: m.state not in ('done', 'cancel'))
        if moves_to_finish:
            moves_to_finish._action_assign()
            for move in moves_to_finish:
                move.quantity = move.product_uom_qty
                for line in move.move_line_ids:
                    if hasattr(line, 'picked'):
                         line.picked = True
            moves_to_finish._action_done()
        self.write({
            'is_finalized': True,
            'date_finished': fields.Datetime.now(),
            'priority': '0',
            'is_locked': True,
        })
        return True
