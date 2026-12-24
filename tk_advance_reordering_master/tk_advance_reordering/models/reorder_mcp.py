# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Tools for AI assistants (Claude Desktop, ChatGPT, Gemini…) through Odoo Enterprise's MCP server (`ai_mcp`).

Each tool is a server action that Odoo offers over MCP. It runs as the logged-in user, so a store user sees no money
and cannot change levels. Changing tools never act directly: new levels wait in Review Changes, and requests for
quotation are drafts a person confirms. On Community (no `ai_mcp`) nothing is created."""
import json

from odoo import _, api, models
from odoo.exceptions import UserError
from odoo.tools import html2plaintext

TOOLS = [
    {'name': 'tk_reorder_what_to_order', 'readonly': True,
     'label': "Reordering: what to order now",
     'description': "Lists the products to order now in Advance Reordering, most urgent first: product, warehouse, "
                    "quantity, vendor and the reason in plain words. Leave warehouse empty for every warehouse.",
     'code': "ai['result'] = model._mcp_lines('order', warehouse)",
     'schema': {'type': 'object', 'properties': {'warehouse': {'type': 'string', 'description': "Warehouse name, or empty"}},
                'required': ['warehouse']}},
    {'name': 'tk_reorder_runs_out', 'readonly': True,
     'label': "Reordering: what runs out before delivery",
     'description': "Lists products whose stock ends before a new order could arrive. Leave warehouse empty for all.",
     'code': "ai['result'] = model._mcp_lines('soon', warehouse)",
     'schema': {'type': 'object', 'properties': {'warehouse': {'type': 'string', 'description': "Warehouse name, or empty"}},
                'required': ['warehouse']}},
    {'name': 'tk_reorder_product', 'readonly': True,
     'label': "Reordering: one product's story",
     'description': "Explains one product's demand, guess and order levels in plain words.",
     'code': "ai['result'] = model._mcp_product(product, warehouse)",
     'schema': {'type': 'object', 'properties': {'product': {'type': 'string'},
                                                'warehouse': {'type': 'string', 'description': "Warehouse name, or empty"}},
                'required': ['product', 'warehouse']}},
    {'name': 'tk_reorder_propose_levels', 'readonly': False,
     'label': "Reordering: propose order levels",
     'description': "Proposes new order levels for a product. They wait in Review Changes for a manager; nothing "
                    "changes before that.",
     'code': "ai['result'] = model._mcp_propose(product, warehouse, order_at, fill_up_to, reason)",
     'schema': {'type': 'object', 'properties': {'product': {'type': 'string'}, 'warehouse': {'type': 'string'},
                                                'order_at': {'type': 'number'}, 'fill_up_to': {'type': 'number'},
                                                'reason': {'type': 'string'}},
                'required': ['product', 'warehouse', 'order_at', 'fill_up_to', 'reason']}},
    {'name': 'tk_reorder_draft_rfq', 'readonly': False,
     'label': "Reordering: draft request for quotation",
     'description': "Makes draft requests for quotation for a vendor's lines to order now. A person confirms them.",
     'code': "ai['result'] = model._mcp_draft_rfq(vendor)",
     'schema': {'type': 'object', 'properties': {'vendor': {'type': 'string'}}, 'required': ['vendor']}},
]


class TkReorderProfileMcp(models.Model):
    _inherit = 'tk.reorder.profile'

    @api.model
    def _tk_mcp_sync(self):
        """Create or update the tools (administrators, Enterprise with AI MCP only)."""
        Action = self.env['ir.actions.server']
        if 'use_in_mcp' not in Action._fields:
            raise UserError(_("AI assistant tools need Odoo Enterprise with the AI MCP app."))
        if not self.env.is_admin():
            raise UserError(_("Only an administrator can offer tools to AI assistants."))
        model = self.env['ir.model']._get('tk.reorder.profile')
        for tool in TOOLS:
            vals = {'name': tool['label'], 'model_id': model.id, 'state': 'code', 'code': tool['code'],
                    'ai_tool_name': tool['name'], 'ai_tool_description': tool['description'],
                    'ai_tool_schema': json.dumps(tool['schema']), 'use_in_mcp': True, 'is_readonly': tool['readonly']}
            action = Action.sudo().search([('ai_tool_name', '=', tool['name'])], limit=1)
            if action:
                action.sudo().write(vals)
            else:
                Action.sudo().create(vals)
        return len(TOOLS)

    def _mcp_find(self, product, warehouse):
        domain = [('product_id.name', 'ilike', product)] if product else []
        if warehouse:
            domain.append(('warehouse_id.name', 'ilike', warehouse))
        return self.search(domain)

    @api.model
    def _mcp_lines(self, what, warehouse):
        field = {'order': 'need_order', 'soon': 'runs_out_first'}[what]
        domain = [(field, '=', True)]
        if warehouse:
            domain.append(('warehouse_id.name', 'ilike', warehouse))
        money = self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner')
        rows = []
        for p in self.search(domain, order='urgency', limit=50):
            row = {'product': p.product_id.display_name, 'warehouse': p.warehouse_id.name,
                   'order_now': p.suggested_qty, 'unit': p.uom_id.name, 'vendor': p.vendor_id.name or '',
                   'stock_lasts_days': p.days_left, 'delivery_days': p.lead_days, 'why': p.why or ''}
            if money:
                row['value'] = round(p.sudo().suggested_value, 2)
            rows.append(row)
        return rows or _("Nothing on that list right now.")

    @api.model
    def _mcp_product(self, product, warehouse):
        profiles = self._mcp_find(product, warehouse)[:3]
        if not profiles:
            return _("No product matches %s.", product)
        return [{'product': p.display_name, 'story': html2plaintext(str(p.story_html or ''))} for p in profiles]

    @api.model
    def _mcp_propose(self, product, warehouse, order_at, fill_up_to, reason):
        if not self.env.user.has_group('tk_advance_reordering.group_tk_reorder_planner'):
            raise UserError(_("Only a Reordering Planner can propose order levels."))
        profile = self._mcp_find(product, warehouse)
        if len(profile) != 1:
            raise UserError(_("Name exactly one product and warehouse (%s found).", len(profile)))
        if order_at < 0 or fill_up_to < order_at:
            raise UserError(_("The fill-up level must be at least the order level, and both zero or more."))
        rule = profile.orderpoint_id
        change = profile._tk_ai_waiting({   # it only waits; a manager decides
            'auto': False, 'note': _("AI assistant: %s", reason)[:300],
            'old_min': rule.product_min_qty if rule else 0.0, 'old_max': rule.product_max_qty if rule else 0.0,
            'new_min': order_at, 'new_max': fill_up_to})
        return _("Proposed for %(product)s: order at %(low)s, fill up to %(high)s. It waits in Review Changes.",
                 product=profile.display_name, low=change.new_min, high=change.new_max)

    @api.model
    def _mcp_draft_rfq(self, vendor):
        lines = self.search([('need_order', '=', True), ('vendor_id.name', 'ilike', vendor)])
        if not lines:
            return _("Nothing to order from %s right now.", vendor)
        action = self.action_create_rfqs(lines.ids)
        orders = self.env['purchase.order'].search(action['domain'])
        return _("Draft requests for quotation made: %s. A person confirms them.", ", ".join(orders.mapped('name')))
