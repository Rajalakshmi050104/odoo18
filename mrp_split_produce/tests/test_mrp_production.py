# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase
from odoo.exceptions import UserError


class TestMrpProduction(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super(TestMrpProduction, cls).setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))


        # Create components and finished products
        cls.component = cls.env['product.product'].create({
            'name': 'Test Component',
            'type': 'consu',
            'is_storable': True,
        })

        cls.finished_product = cls.env['product.product'].create({
            'name': 'Test Finished Product',
            'type': 'consu',
            'is_storable': True,
        })

        # Add some stock for the component
        cls.stock_location = cls.env.ref('stock.stock_location_stock')
        cls.env['stock.quant']._update_available_quantity(
            cls.component, cls.stock_location, 100.0)

        # Create BOM
        cls.bom = cls.env['mrp.bom'].create({
            'product_tmpl_id': cls.finished_product.product_tmpl_id.id,
            'product_qty': 1.0,
            'type': 'normal',
            'bom_line_ids': [
                (0, 0, {
                    'product_id': cls.component.id,
                    'product_qty': 2.0,
                }),
            ]
        })

    def test_mrp_split_produce_flow(self):
        """Test the custom production flow:
        action_produce_all_custom -> action_finalize_mo"""
        # Create MO
        mo = self.env['mrp.production'].create({
            'product_id': self.finished_product.id,
            'product_qty': 5.0,
            'bom_id': self.bom.id,
        })

        # Confirm MO
        mo.action_confirm()
        self.assertEqual(mo.state, 'confirmed')

        # Call custom produce all
        res = mo.action_produce_all_custom()

        # Verify state after custom produce
        self.assertTrue(mo.is_partially_produced)
        self.assertFalse(mo.is_finalized)
        self.assertEqual(mo.state, 'progress')

        # Verify raw moves are done
        for move in mo.move_raw_ids:
            self.assertEqual(move.state, 'done')

        # Verify finished moves are NOT done yet
        for move in mo.move_finished_ids:
            self.assertNotEqual(move.state, 'done')

        # Call finalize MO
        mo.action_finalize_mo()

        # Verify state after finalize
        self.assertTrue(mo.is_finalized)
        self.assertEqual(mo.state, 'done')

        # Verify finished moves are done
        for move in mo.move_finished_ids:
            self.assertEqual(move.state, 'done')


    def test_mrp_finalize_without_produce(self):
        """Test calling action_finalize_mo before
        action_produce_all_custom raises an error"""

        # Create MO
        mo = self.env['mrp.production'].create({
            'product_id': self.finished_product.id,
            'product_qty': 2.0,
            'bom_id': self.bom.id,
        })
        mo.action_confirm()

        # Should raise UserError if trying to finalize without producing first
        with self.assertRaises(UserError):
            mo.action_finalize_mo()

