# -*- coding: utf-8 -*-
###############################################################################
#
#    Cybrosys Technologies Pvt. Ltd.
#
#    Copyright (C) 2026-TODAY Cybrosys Technologies(<https://www.cybrosys.com>)
#    Author: Cybrosys Technologies (odoo@cybrosys.com)
#
#    This program is under the terms of the Odoo Proprietary License v1.0
#    (OPL-1) It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
#
#    THE SOFTWARE IS PROVIDED “AS IS”, WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
#    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
#    FITNESS FOR A PARTICULAR PURPOSE AND NON INFRINGEMENT. IN NO EVENT SHALL
#    THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,DAMAGES OR OTHER
#    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE,ARISING
#    FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
#    DEALINGS IN THE SOFTWARE.
#
###############################################################################
"""Model to get the report values"""
from odoo import api, models
from odoo.exceptions import ValidationError


class StockValuationReport(models.AbstractModel):
    """This class used to prepares the data that will be used to generate the
     inventory valuation PDF report."""
    _name = "report.stock_valuation_report.report_inventory_valuation"
    _description = "Model to print the pdf report of the inventory Valuation"

    @api.model
    def _get_report_values(self, doc_ids, data):
        """
               Prepare the values for the inventory valuation PDF report.
               :param docids: the IDs of the records that will be used to
               generate the report.
               :type docids: list
               :param data: the data used to filter the records that will be
               displayed in the report.
               :type data: dict
               :return: a dictionary containing the report data.
               :rtype: dict
               :raise: ValidationError if no data is found that matches the
               specified filters.
               This method prepares the data that will be used to generate the
               inventory valuation PDF report.
               It takes a list of document IDs and a dictionary of filters as
               input, and returns a dictionary
               containing the data that will be displayed in the report."""
        product_id = []
        query = """select product_product.id as product_id,
        COALESCE(product_product.default_code,
                 product_template.default_code) as default_code,
            product_template.name->>'en_US' as name, product_category.name 
            as category from product_template join 
            product_product on product_product.product_tmpl_id = 
            product_template.id join product_category on 
            product_template.categ_id = product_category.id"""

        def get_data(res):
            """return data details for report"""
            val_sum = 0
            len_res = len(res)
            for rec in res:
                product_id.append(rec['product_id'])

            from_date = data.get('from_date')
            end_date = data.get('end_date')

            # Compute internal location IDs once
            internal_location_ids = self.env['stock.location'].search(
                [('usage', '=', 'internal')]).ids

            for i in range(len_res):
                pid = product_id[i]
                product = self.env['product.product'].browse(pid)

                # Current on-hand qty from stock.quant
                quants = self.env['stock.quant'].search([
                    ('location_id', 'in', internal_location_ids),
                    ('product_id', '=', pid),
                ])
                internal_qty = sum(quants.mapped('quantity'))

                # ── RECEIVED: supplier→internal, within date range ──────
                rcv_domain = [
                    ('product_id', '=', pid),
                    ('location_id.usage', '=', 'supplier'),
                    ('location_dest_id.usage', '=', 'internal'),
                    ('state', '=', 'done'),
                    ('is_inventory', '=', False),
                ]
                if from_date:
                    rcv_domain.append(('date', '>=', from_date))
                if end_date:
                    rcv_domain.append(('date', '<=', end_date))
                received_qty = sum(
                    self.env['stock.move'].search(rcv_domain).mapped(
                        'product_qty'))

                # ── SALES: internal→customer, within date range ─────────
                sale_domain = [
                    ('product_id', '=', pid),
                    ('location_id.usage', '=', 'internal'),
                    ('location_dest_id.usage', '=', 'customer'),
                    ('state', '=', 'done'),
                    ('is_inventory', '=', False),
                ]
                if from_date:
                    sale_domain.append(('date', '>=', from_date))
                if end_date:
                    sale_domain.append(('date', '<=', end_date))
                sale_qty = sum(
                    self.env['stock.move'].search(sale_domain).mapped(
                        'product_qty'))

                # ── ADJUSTMENT: is_inventory moves, within date range ───
                adj_in_domain = [
                    ('product_id', '=', pid),
                    ('is_inventory', '=', True),
                    ('location_dest_id', 'in', internal_location_ids),
                    ('state', '=', 'done'),
                ]
                adj_out_domain = [
                    ('product_id', '=', pid),
                    ('is_inventory', '=', True),
                    ('location_id', 'in', internal_location_ids),
                    ('state', '=', 'done'),
                ]
                if from_date:
                    adj_in_domain.append(('date', '>=', from_date))
                    adj_out_domain.append(('date', '>=', from_date))
                if end_date:
                    adj_in_domain.append(('date', '<=', end_date))
                    adj_out_domain.append(('date', '<=', end_date))
                adj_in = sum(self.env['stock.move'].search(
                    adj_in_domain).mapped('product_qty'))
                adj_out = sum(self.env['stock.move'].search(
                    adj_out_domain).mapped('product_qty'))
                adjustment = adj_in - adj_out

                # ── BEGINNING: back-calculated from current state ────────
                # beginning + received - sales + adjustment = internal
                # => beginning = internal - received + sales - adjustment
                beginning = internal_qty - received_qty + sale_qty - adjustment

                # ── VALUATION ────────────────────────────────────────────
                # value_svl is compute_sudo=True and ignores with_company(),
                # so it returns 0 when called from report context.
                # Instead, compute directly:
                #  • Standard Price: qty × cost_price  (works even for demo
                #    products that have stock but no SVL records)
                #  • AVCO / FIFO: sum all SVL values for this product+company
                costing_method = product.categ_id.property_cost_method
                company_id = data.get('my_company_id') or self.env.company.id
                if costing_method == 'standard':
                    total_value = internal_qty * product.standard_price
                else:
                    svl_records = self.env['stock.valuation.layer'].sudo().search([
                        ('product_id', '=', pid),
                        ('company_id', '=', company_id),
                    ])
                    total_value = sum(svl_records.mapped('value'))

                res[i]['costing_method'] = product.categ_id.property_cost_method
                res[i]['standard_price'] = product.standard_price
                res[i]['sale_qty'] = sale_qty
                res[i]['received_qty'] = received_qty
                res[i]['beginning'] = beginning
                res[i]['valuation'] = total_value
                res[i]['internal'] = internal_qty
                res[i]['adjustment'] = adjustment
                val_sum += total_value
                res[i]['valuation_sum'] = val_sum
            return res
        # Use WHERE 1=1 base so AND clauses can always be safely appended
        query += " WHERE 1=1"
        if data['my_company_id']:
            # Use LEFT JOIN + IS NULL to include products shared across all
            # companies (product_template.company_id = NULL means all companies)
            query += f""" AND (product_template.company_id = {data['my_company_id']}
            OR product_template.company_id IS NULL)"""
        # date range filters movements (not product create_date)
        product = tuple(data['products'])
        categories = tuple(data['categories'])
        if data['filter_by'] == 'product':
            if len(product) == 1:
                query += f""" AND product_product.id = {product[0]}"""
            elif len(product) > 1:
                query += f""" AND product_product.id IN {product}"""
            else:
                raise ValidationError('No Product Found')
        elif data['filter_by'] == 'category':
            if len(categories) == 1:
                query += f""" AND product_category.id = {categories[0]}"""
            elif len(categories) > 1:
                query += f""" AND product_category.id IN {categories}"""
            else:
                raise ValidationError('No Category Found')
        self.env.cr.execute(query)
        record = self.env.cr.dictfetchall()
        if len(record) > 0:
            result = get_data(record)
            return {
                'data': data,
                'company': self.env.company,
                'result': result,
            }
        else:
            raise ValidationError('No Data Found !')
