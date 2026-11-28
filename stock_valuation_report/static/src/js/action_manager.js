/** @odoo-module */
/**
 * @module ir.actions.report handlers
 * @description Contains handlers for generating XLSX reports in Odoo
 */

import { registry } from "@web/core/registry";
import { BlockUI } from "@web/core/ui/block_ui";
import { download } from "@web/core/network/download";
/**
 * Add handler for generating XLSX reports.
 * @param {Object} action - The action object containing report information
 * @returns {Promise} - A Promise that resolves when the report is generated and downloaded
 */
registry.category("ir.actions.report handlers").add("xlsx", async (action, options, env) => {
	if (action.report_type === 'xlsx') {
		env.services.ui.block();
		try {
			await download({
				url: '/xlsx_reports',
				data: action.data,
			});
		} finally {
			env.services.ui.unblock();
		}
	}
});
