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
import io
import json

from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import date_utils, json_default

try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter


class ValuationReport(models.TransientModel):
    """Valuation report xlsx template """
    _name = 'valuation.report'
    _description = 'creating new model for valuation report xlsx template'

    company_id = fields.Many2one("res.company", string="Company",
                                 required=True,
                                 help="Choose one company")
    warehouse_ids = fields.Many2many("stock.warehouse",
                                     string="Warehouse", required=True,
                                     help="Providing warehouse details")
    product_ids = fields.Many2many("product.product",
                                   help="Select the products",)
    category_ids = fields.Many2many("product.category",
                                    string="Category",
                                    help="Select the category")
    filter_by = fields.Selection(
        [('product', 'Product'), ('category', 'Category')], string='Filter By',
        help="Select the filter condition")
    start_date = fields.Datetime(string="Start Date",
                                 help="select the start date")
    end_date = fields.Datetime(string="End Date", help="select the end date")
    summary = fields.Boolean(string="Summary", help="Print Summary Report")

    @api.onchange('company_id')
    def _compute_warehouse(self):
        """Select one company then the company warehouses are only show"""
        if self.company_id:
            self.warehouse_ids = self.env['stock.warehouse'].search([
                ('company_id', '=', self.company_id.id)
            ]).ids
        else:
            self.warehouse_ids = False
        return {'domain': {
            'warehouse_ids': [('company_id', '=', self.company_id.id)]}}

    def action_btn_pdf(self):
        """Function to print pdf report"""
        product = self.env['product.product'].search(
            [('type', '=', 'consu')])
        default_code = []
        product_ids = []
        category_ids = []
        warehouse = [rec.name for rec in self.warehouse_ids]
        if self.filter_by == "product":
            default_code = [rec.default_code for rec in self.product_ids]
            product_ids = [int(rec.id) for rec in self.product_ids]

        if self.filter_by == "category":
            category_ids = [int(rec.id) for rec in self.category_ids]
        data = {
            'from_date': self.start_date,
            'end_date': self.end_date,
            'my_company': self.company_id.name,
            'my_company_id': self.company_id.id,
            'currency': self.company_id.currency_id.name,
            'warehouse': warehouse,
            'filter_by': self.filter_by,
            'products': product_ids,
            'default_code': default_code,
            'categories': category_ids,
            'summary': self.summary,
            'all_product': product,
        }
        return self.env.ref(
            'stock_valuation_report.action_report_valuation_report').report_action(
            self, data=data)

    def action_btn_xlsx(self):
        """Function to print xlsx report"""
        if self.warehouse_ids:
            warehouse_names = [rec.name for rec in self.warehouse_ids]
            warehouse = ', '.join(warehouse_names)
        if str(self.start_date) > str(self.end_date):
            raise ValidationError('Start Date must be less than End Date')

        query = """select product_product.id as product_id,
         COALESCE(product_product.default_code,
                  product_template.default_code) as default_code,
         product_template.name->>'en_US' as name,
         product_category.name as category from product_template join               
         product_product on product_product.product_tmpl_id = 
         product_template.id join product_category on                   
         product_template.categ_id = product_category.id """

        def get_data(res):
            """Function to compute xlsx report data using same logic as PDF"""
            pid_list = [rec['product_id'] for rec in res]
            len_res = len(res)

            from_date = fields.Datetime.to_string(self.start_date) if self.start_date else False
            end_date = fields.Datetime.to_string(self.end_date) if self.end_date else False

            # Compute internal location IDs once
            internal_location_ids = self.env['stock.location'].search(
                [('usage', '=', 'internal')]).ids

            for i in range(len_res):
                pid = pid_list[i]
                product = self.env['product.product'].browse(pid)

                # ── INTERNAL: current on-hand qty from stock.quant ──────
                quants = self.env['stock.quant'].search([
                    ('location_id', 'in', internal_location_ids),
                    ('product_id', '=', pid),
                ])
                internal_qty = sum(quants.mapped('quantity'))

                # ── RECEIVED: supplier→internal moves, within date range ─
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

                # ── SALES: internal→customer moves, within date range ────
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

                # ── ADJUSTMENT: is_inventory moves, within date range ────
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
                # beginning = internal - received + sales - adjustment
                # This satisfies: beginning + received - sales + adjustment = internal
                # Avoids unreliable date comparison of stock.move.date (scheduled
                # date) which can differ between datetime object and string format.
                beginning = internal_qty - received_qty + sale_qty - adjustment

                # ── VALUATION ────────────────────────────────────────────
                # Standard Price: qty × standard_price (correct even if no
                # SVL records exist, e.g. demo data or manually added quants)
                # AVCO / FIFO: direct SVL sum with explicit company filter
                costing_method = product.categ_id.property_cost_method
                if costing_method == 'standard':
                    total_value = internal_qty * product.standard_price
                else:
                    svl_records = self.env['stock.valuation.layer'].sudo().search([
                        ('product_id', '=', pid),
                        ('company_id', '=', self.company_id.id),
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
            return res

        product_ids = [rec.id for rec in self.product_ids]
        category_ids = [rec.id for rec in self.category_ids]
        # Use WHERE 1=1 base so AND clauses can always be safely appended
        query += " WHERE 1=1"
        if self.company_id:
            # Include products shared across all companies (NULL company_id)
            query += f""" AND (product_template.company_id = {self.company_id.id}
            OR product_template.company_id IS NULL)"""
        product = tuple(product_ids)
        categories = tuple(category_ids)
        if self.filter_by == 'product':
            if len(product) == 1:
                query += f""" AND product_product.id = {product[0]}"""
            elif len(product) > 1:
                query += f""" AND product_product.id IN {product}"""
            else:
                raise ValidationError('No Product Found')
        if self.filter_by == 'category':
            if len(categories) == 1:
                query += f""" AND product_category.id = {categories[0]}"""
            elif len(categories) > 1:
                query += f""" AND product_category.id IN {categories}"""
            else:
                raise ValidationError('No Category Found')
        self.env.cr.execute(query)
        record = self.env.cr.dictfetchall()
        result = get_data(record)
        data = {
            'from_date': self.start_date,
            'end_date': self.end_date,
            'my_company': self.company_id.name,
            'currency': self.company_id.currency_id.name,
            'warehouse': warehouse,
            'summary': self.summary,
            'excel_result': result
        }
        return {
            'type': 'ir.actions.report',
            'report_type': 'xlsx',
            'data': {
                'model': 'valuation.report',
                'output_format': 'xlsx',
                'options': json.dumps(data, default=json_default),
                'report_name': 'Excel Report Name',
            }
        }

    def get_xlsx_report(self, data, response):
        """xlsx report template"""
        output = io.BytesIO()
        workbook = xlsxwriter.Workbook(output, {'in_memory': True})
        sheet = workbook.add_worksheet()
        cell_format = workbook.add_format({'font_size': '12px'})
        head = workbook.add_format(
            {'align': 'center', 'bold': True, 'font_size': '20px'})
        txt = workbook.add_format({'align': 'center', 'font_size': '10px'})
        columns = ['B:B', 'C:C', 'D:D', 'E:E', 'F:F', 'G:G', 'H:H', 'I:I',
                   'J:J', 'K:K', 'L:L', 'M:M', 'N:N']
        for column in columns:
            sheet.set_column(column, 20)
        if data['summary']:
            sheet.merge_range('B2:I3', 'Summary Valuation REPORT', head)
            if data['from_date']:
                sheet.write('B5', 'Start Date', cell_format)
                sheet.write('B6', data['from_date'], txt)
            if data['end_date']:
                sheet.write('D5', 'End Date', cell_format)
                sheet.write('D6', data['end_date'], txt)
            if data['my_company']:
                sheet.write('F5', 'Company', cell_format)
                sheet.write('F6', data['my_company'], txt)
            if data['warehouse']:
                sheet.merge_range('G5:H5', 'Warehouse(s)', cell_format)
                sheet.merge_range('G6:H6', data['warehouse'], txt)
            if data['currency']:
                sheet.write('I5', 'Currency', cell_format)
                sheet.write('I6', data['currency'], txt)
            sheet.write('B8', 'Sl.No', txt)
            sheet.write('C8', 'Name', txt)
            sheet.write('D8', 'Category', txt)
            sheet.write('E8', 'Beginning', txt)
            sheet.write('F8', 'Internal', txt)
            sheet.write('G8', 'Received', txt)
            sheet.write('H8', 'Sales', txt)
            sheet.write('I8', 'Adjustment', txt)
            sheet.write('J8', 'Ending', txt)
            sheet.write('K8', 'Valuation', txt)
            row_number = 9
            column_number = 1
            count = 1
            for i in data['excel_result']:
                sheet.write(row_number, column_number, count, txt)
                sheet.write(row_number, column_number + 1, i['name'], txt)
                sheet.write(row_number, column_number + 2, i['category'], txt)
                sheet.write(row_number, column_number + 3,
                            i['beginning'], txt)
                sheet.write(row_number, column_number + 4, i['internal'], txt)
                sheet.write(row_number, column_number + 5, i['received_qty'],
                            txt)
                sheet.write(row_number, column_number + 6, i['sale_qty'], txt)
                sheet.write(row_number, column_number + 7, i['adjustment'],
                            txt)
                sheet.write(row_number, column_number + 8,
                            i['internal'], txt)
                sheet.write(row_number, column_number + 9, i['valuation'],
                            txt)
                row_number += 1
                count += 1
            workbook.close()
            output.seek(0)
            response.stream.write(output.read())
            output.close()
        else:
            sheet.merge_range('B2:I3', 'Inventory Valuation REPORT', head)
            if data['from_date']:
                sheet.write('B5', 'Start Date', cell_format)
                sheet.write('B6', data['from_date'], txt)
            if data['end_date']:
                sheet.write('D5', 'End Date', cell_format)
                sheet.write('D6', data['end_date'], txt)
            if data['my_company']:
                sheet.write('F5', 'Company', cell_format)
                sheet.write('F6', data['my_company'], txt)
            if data['warehouse']:
                sheet.merge_range('G5:H5', 'Warehouse(s)', cell_format)
                sheet.merge_range('G6:H6', data['warehouse'], txt)
            if data['currency']:
                sheet.write('I5', 'Currency', cell_format)
                sheet.write('I6', data['currency'], txt)
            sheet.write('B9', 'Sl.No', txt)
            sheet.write('C9', 'Default Code', txt)
            sheet.write('D9', 'Name', txt)
            sheet.write('E9', 'Category', txt)
            sheet.write('F9', 'Costing Method', txt)
            sheet.write('G9', 'Cost Price', txt)
            sheet.write('H9', 'Beginning', txt)
            sheet.write('I9', 'Internal', txt)
            sheet.write('J9', 'Received', txt)
            sheet.write('K9', 'Sales', txt)
            sheet.write('L9', 'Adjustment', txt)
            sheet.write('M9', 'Ending', txt)
            sheet.write('N9', 'Valuation', txt)
            row_number = 10
            column_number = 1
            count = 1
            for i in data['excel_result']:
                sheet.write(row_number, column_number, count, txt)
                sheet.write(row_number, column_number + 1,
                            i['default_code'] or '', txt)
                sheet.write(row_number, column_number + 2, i['name'], txt)
                sheet.write(row_number, column_number + 3, i['category'], txt)
                sheet.write(row_number, column_number + 4, i['costing_method'],
                            txt)
                sheet.write(row_number, column_number + 5, i['standard_price'],
                            txt)
                sheet.write(row_number, column_number + 6,
                            i['beginning'], txt)
                sheet.write(row_number, column_number + 7, i['internal'], txt)
                sheet.write(row_number, column_number + 8, i['received_qty'],
                            txt)
                sheet.write(row_number, column_number + 9, i['sale_qty'], txt)
                sheet.write(row_number, column_number + 10, i['adjustment'],
                            txt)
                sheet.write(row_number, column_number + 11,
                            i['internal'], txt)
                sheet.write(row_number, column_number + 12, i['valuation'],
                            txt)
                row_number += 1
                count += 1
            workbook.close()
            output.seek(0)
            response.stream.write(output.read())
            output.close()
