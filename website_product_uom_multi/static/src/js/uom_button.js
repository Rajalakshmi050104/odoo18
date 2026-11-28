/** @odoo-module **/
import { WebsiteSale } from '@website_sale/js/website_sale';
import { rpc } from "@web/core/network/rpc";

const jq = window.jQuery;

WebsiteSale.include({
    events: Object.assign({}, WebsiteSale.prototype.events || {}, {
        'change select#o_uom_dropdown': '_onChangeUom',
    }),

    /**
     * Event handler for changing the Unit of Measure selection dropdown.
     *
     * @private
     * @param {Event} ev - The change event from the UoM dropdown.
     */
    _onChangeUom: function (ev) {
        this._getCombinationInfo(ev);
    },

    /**
     * Updates the root product state with the selected UoM ID.
     *
     * Extracts the underlying DOM element from the jQuery-wrapped form so that
     * native querySelector can be used without relying on the global $ shorthand.
     *
     * @override
     * @param {jQuery} form - The jQuery-wrapped form container element passed by Odoo core.
     * @param {number} productId - The product ID.
     * @param {number} productTemplateId - The product template ID.
     */
    _updateRootProduct(form, productId, productTemplateId) {
        this._super(...arguments);
        const formEl = form && form[0];
        const uomEl = formEl ? formEl.querySelector('select#o_uom_dropdown') : null;
        if (uomEl) {
            this.rootProduct.uom_id = parseInt(uomEl.value, 10);
        }
    },

    /**
     * Injects additional RPC parameters including the selected custom UoM ID.
     *
     * @override
     * @returns {Object} The additional RPC parameters.
     */
    _getAdditionalRpcParams() {
        let params = this._super ? this._super(...arguments) : {};
        const el = this.el && this.el.jquery ? this.el[0] : this.el;
        const uomEl = el ? el.querySelector('select#o_uom_dropdown') : null;
        if (uomEl) {
            params.uom_id = parseInt(uomEl.value, 10);
        } else if (this.rootProduct && this.rootProduct.uom_id) {
            params.uom_id = this.rootProduct.uom_id;
        }
        return params;
    },

    /**
     * Retrieves combination information including custom selected UoM.
     *
     * Uses vanilla DOM APIs for element resolution and wraps elements with
     * the explicitly imported jQuery reference only when passing them to
     * Odoo core mixin methods that require jQuery objects.
     *
     * @override
     * @param {Event} ev - The triggering event. May be a native Event or a
     *   jQuery.Event with a jQuery-wrapped target, as passed by _onConfigured.
     * @returns {Promise} Resolves when combination info is fetched and applied.
     */
    _getCombinationInfo: function (ev) {
        let target = ev && ev.target;
        if (target && target.jquery) {
            target = target[0];
        }

        if (target && target.classList && target.classList.contains('variant_custom_value')) {
            return Promise.resolve();
        }

        const el = this.el && this.el.jquery ? this.el[0] : this.el;
        const parentEl = target ? target.closest('.js_product') : (el ? el.querySelector('.js_product') : null);
        if (!parentEl) {
            return Promise.resolve();
        }
        const parentJq = jq(parentEl);
        const combination = this.getSelectedVariantValues(parentJq);
        let parentCombination;

        const uomEl = parentEl.querySelector('select#o_uom_dropdown');
        const uomId = uomEl ? parseInt(uomEl.value, 10) : false;

        if (parentEl.classList.contains('main_product')) {
            const exclusionsEl = parentEl.querySelector('ul[data-attribute_exclusions]');
            if (exclusionsEl) {
                let exclusionsData;
                try {
                    exclusionsData = JSON.parse(exclusionsEl.getAttribute('data-attribute_exclusions') || '{}');
                } catch (e) {
                    exclusionsData = {};
                }
                parentCombination = exclusionsData.parent_combination;
            }

            const uniqueId = parentEl.dataset.uniqueId;
            const optProducts = parentEl.parentElement.querySelectorAll(`[data-parent-unique-id='${uniqueId}']`);

            for (const optionalProduct of optProducts) {
                const currentOptProductJq = jq(optionalProduct);
                const childCombination = this.getSelectedVariantValues(currentOptProductJq);
                const productTemplateIdVal = optionalProduct.querySelector('.product_template_id');
                const productTemplateId = productTemplateIdVal ? parseInt(productTemplateIdVal.value) : 0;
                const addQtyEl = optionalProduct.querySelector('input[name="add_qty"]');
                const addQty = addQtyEl ? parseInt(addQtyEl.value) : 1;

                rpc('/website_sale/get_combination_info', {
                    'product_template_id': productTemplateId,
                    'product_id': this._getProductId(currentOptProductJq),
                    'combination': childCombination,
                    'add_qty': addQty,
                    'uom': uomId,
                    'parent_combination': combination,
                    'context': this.context,
                    ...this._getOptionalCombinationInfoParam(currentOptProductJq),
                }).then((combinationData) => {
                    if (this._shouldIgnoreRpcResult()) {
                        return;
                    }
                    this._onChangeCombination(ev, currentOptProductJq, combinationData);
                    this._checkExclusions(currentOptProductJq, childCombination, combinationData.parent_exclusions);
                });
            }
        } else {
            const mainProductEl = parentEl.parentElement.querySelector('.js_product.in_cart.main_product');
            parentCombination = mainProductEl ? this.getSelectedVariantValues(jq(mainProductEl)) : undefined;
        }

        const addQtyEl = parentEl.querySelector('input[name="add_qty"]');
        const addQty = addQtyEl ? parseInt(addQtyEl.value) : 1;
        const productTemplateIdVal = parentEl.querySelector('.product_template_id');
        const productTemplateId = productTemplateIdVal ? parseInt(productTemplateIdVal.value) : 0;

        return rpc('/website_sale/get_combination_info', {
            'product_template_id': productTemplateId,
            'product_id': this._getProductId(parentJq),
            'combination': combination,
            'add_qty': addQty,
            'parent_combination': parentCombination,
            'uom': uomId,
            'context': this.context,
            ...this._getOptionalCombinationInfoParam(parentJq),
        }).then((combinationData) => {
            if (this._shouldIgnoreRpcResult()) {
                return;
            }
            this._onChangeCombination(ev, parentJq, combinationData);
            this._checkExclusions(parentJq, combination, combinationData.parent_exclusions);
        });
    },
});
