# -*- coding: utf-8 -*-
################################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>).
#    Author: Cybrosys Technologies (odoo@cybrosys.info)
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
################################################################################
from odoo import http
from odoo.http import request

from odoo.addons.website_sale.controllers.variant import WebsiteSaleVariantController


class WebsiteSaleVariantController(WebsiteSaleVariantController):
    """
    Extends the existing `WebsiteSaleVariantController` to enhance combination
    information handling on the website, specifically adding support for
    unit of measure (UoM)–based pricing updates.
    """
    @http.route('/website_sale/get_combination_info', type='json',
                auth='public',
                methods=['POST'], website=True)
    def get_combination_info_website(
            self, product_template_id, product_id, combination, add_qty,
            uom=False,
            parent_combination=None,
            **kwargs
    ):
        """ Retrieve and update product combination information for the website shop. """
        product_template = request.env['product.template'].sudo().browse(int(product_template_id))
        product = request.env['product.product']
        if product_id:
            product = request.env['product.product'].sudo().browse(int(product_id))
        elif combination:
            ptavs = request.env['product.template.attribute.value'].browse(combination)
            product = product_template._get_variant_for_combination(ptavs)
        
        default_uom = product.uom_id or product_template.uom_id

        selected_uom_id = None
        if uom:
            uom_rec = request.env['uom.uom'].browse(int(uom))
            if uom_rec.exists() and uom_rec.category_id == default_uom.category_id:
                selected_uom_id = uom_rec
                request.session['uom_id'] = uom_rec.id
        else:
            session_uom_id = request.session.get('uom_id')
            if session_uom_id:
                uom_rec = request.env['uom.uom'].browse(session_uom_id)
                if uom_rec.exists() and uom_rec.category_id == default_uom.category_id:
                    selected_uom_id = uom_rec

        if selected_uom_id:
            qty_in_default_uom = selected_uom_id._compute_quantity(add_qty, default_uom)
            res = super(WebsiteSaleVariantController, self).get_combination_info_website(
                product_template_id=product_template_id, product_id=product_id,
                combination=combination, add_qty=qty_in_default_uom,
                parent_combination=parent_combination, **kwargs)
            
            ratio = selected_uom_id._compute_quantity(1.0, default_uom)
            res['price'] = res['price'] * ratio
            res['list_price'] = res['list_price'] * ratio
            if res.get('compare_list_price'):
                res['compare_list_price'] = res['compare_list_price'] * ratio
        else:
            res = super(WebsiteSaleVariantController, self).get_combination_info_website(
                product_template_id=product_template_id, product_id=product_id,
                combination=combination, add_qty=add_qty,
                parent_combination=parent_combination, **kwargs)

        return res
