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
from odoo import api, fields, models
from odoo.exceptions import ValidationError


class NhsTrust(models.Model):
    """Extend NHS Trust model to support governance structures in Wales and Northern Ireland.

    Accommodates the devolved organizational hierarchies:
    - NHS Wales: Trusts must link to a Welsh Local Health Board (LHB), except
      national trusts (e.g. WAST, Velindre, PHW).
    - HSC Northern Ireland: Operates under an integrated Health and Social Care
      structure with no intermediate commissioning body (no ICBs, ICSs, or LHBs).
    """
    _inherit = 'nhs.trust'


    health_system = fields.Selection(
        selection_add=[
            ('nhs_wales', 'NHS Wales'),
            ('hsc_ni', 'HSC Northern Ireland'),
        ],
        ondelete={'nhs_wales': 'set default', 'hsc_ni': 'set default'},
        help="Select the UK nation health system this trust belongs to.",
    )
    welsh_lhb_id = fields.Many2one(
        'nhs.welsh.lhb',
        string='Local Health Board (Wales)',
        index=True,
        ondelete='restrict',
        help="Welsh Local Health Board. Required when health_system='nhs_wales' (except national Welsh trusts).",
    )

    @api.onchange('health_system')
    def _onchange_health_system(self):
        """Reset intermediate governance bodies and update domain filters on system change.

        Clears non-applicable fields when switching between UK health systems:
        - For NHS Wales: Clears ICB, ICS, and Scottish Health Board fields, and
          filters regions and trust types to Welsh-compatible records.
        - For HSC Northern Ireland: Clears ICB, ICS, Health Board, and Welsh LHB
          fields, and restricts region and trust type domains to NI.
        - For other health systems: Resets Welsh LHB link.
        """
        res = super()._onchange_health_system()
        if self.health_system == 'nhs_wales':
            self.icb_id = False
            self.ics_id = False
            self.health_board_id = False
            return {
                'domain': {
                    'region_id': [('health_system', '=', 'nhs_wales')],
                    'trust_type_id': [('health_system', 'in', ('nhs_wales', 'both'))],
                }
            }
        elif self.health_system == 'hsc_ni':
            self.icb_id = False
            self.ics_id = False
            self.health_board_id = False
            self.welsh_lhb_id = False
            return {
                'domain': {
                    'region_id': [('health_system', '=', 'hsc_ni')],
                    'trust_type_id': [('health_system', 'in', ('hsc_ni', 'both'))],
                }
            }
        else:
            self.welsh_lhb_id = False
        return res

    @api.constrains('health_system', 'icb_id', 'health_board_id', 'welsh_lhb_id', 'region_id', 'trust_type_id')
    def _check_governance_link(self):
        """Validate statutory regional governance and intermediate hierarchy links.

        Enforces nationwide regulatory consistency:
        - Region must belong to the selected health system.
        - NHS England trusts require an ICB and cannot have Welsh LHBs or Scottish Health Boards.
        - NHS Scotland trusts require a Health Board and cannot have English ICBs/ICSs or Welsh LHBs.
        - NHS Wales trusts require a Welsh Local Health Board unless designated as a national
          trust type ('WELSH_NATIONAL' or 'WELSH_SHA'), and cannot link to English or Scottish bodies.
        - HSC Northern Ireland trusts cannot link to any intermediate bodies.
        Skipped during automated ODS synchronisation (context flag 'nhs_ods_sync').
        """
        if self.env.context.get('nhs_ods_sync'):
            return
        for trust in self:
            sys = trust.health_system
            if trust.region_id and trust.region_id.health_system != sys:
                raise ValidationError(self.env._(
                    "Region '%s' does not belong to the selected health system.",
                    trust.region_id.name
                ))
            if sys == 'nhs_england':
                if not trust.icb_id:
                    raise ValidationError(self.env._("English trusts must have an ICB."))
                if trust.health_board_id or trust.welsh_lhb_id:
                    raise ValidationError(self.env._("English trusts cannot have a Welsh LHB or Scottish Health Board."))
            elif sys == 'nhs_scotland':
                if not trust.health_board_id:
                    raise ValidationError(self.env._("Scottish trusts must have a Health Board."))
                if trust.icb_id or trust.ics_id or trust.welsh_lhb_id:
                    raise ValidationError(self.env._("Scottish trusts cannot have an English ICB/ICS or Welsh LHB."))
            elif sys == 'nhs_wales':
                is_national = trust.trust_type_id.code in ('WELSH_NATIONAL', 'WELSH_SHA')
                if not is_national and not trust.welsh_lhb_id:
                    raise ValidationError(self.env._(
                        "Welsh trusts must have a Local Health Board unless they are a national trust "
                        "(e.g. WAST, Velindre, PHW)."
                    ))
                if trust.icb_id or trust.ics_id or trust.health_board_id:
                    raise ValidationError(self.env._("Welsh trusts cannot have an English ICB/ICS or Scottish Health Board."))
            elif sys == 'hsc_ni':
                if trust.icb_id or trust.ics_id or trust.health_board_id or trust.welsh_lhb_id:
                    raise ValidationError(self.env._("NI HSC Trusts cannot have any intermediate body."))

