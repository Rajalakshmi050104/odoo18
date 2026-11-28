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
from odoo import api, models
from odoo.http import request
from odoo.addons.website.models import ir_http



class ProductTemplate(models.Model):
    """
    Inherits the product.template model to extend its functionality.
    """
    _inherit = 'product.template'

    def _get_contextual_price(self, product=None):
        """
        Get the contextual price of a product based on the current pricelist,
        quantity, unit of measure (UOM), and date. If the UOM is not specified
        in the context, it checks the session for a UOM ID.
        """
        self.ensure_one()
        pricelist = self._get_contextual_pricelist()
        quantity = self.env.context.get('quantity', 1.0)
        uom_id = self.env.context.get('uom')
        
        # Check if uom_id is available in the session
        if not uom_id and request and request.session and request.session.get('uom_id'):
            sess_uom = self.env['uom.uom'].browse(request.session['uom_id'])
            prod_or_self = product or self
            if sess_uom.exists() and sess_uom.category_id == prod_or_self.uom_id.category_id:
                uom_id = sess_uom.id

        date = self.env.context.get('date')
        uom = self.env['uom.uom'].browse(uom_id) if uom_id else (product or self).uom_id
        return pricelist._get_product_price(product or self, quantity, uom=uom,
                                            date=date)

    @api.model
    def _get_additional_configurator_data(
            self, product_or_template, date, currency, pricelist, **kwargs
    ):
        """ Override of `sale` to append tracking data.

        :param product.product|product.template product_or_template: The product for which to get
            additional data.
        :param datetime date: The date to use to compute prices.
        :param res.currency currency: The currency to use to compute prices.
        :param product.pricelist pricelist: The pricelist to use to compute prices.
        :param dict kwargs: Locally unused data passed to `super`.
        :rtype: dict
        :return: A dict containing additional data about the specified product.
        """
        data = super()._get_additional_configurator_data(
            product_or_template, date, currency, pricelist, **kwargs
        )

        if ir_http.get_request_website():
            data.update({
                # The following fields are needed for tracking.
                'category_name': product_or_template.categ_id.name,
                'currency_name': currency.name,
            })
        return data