# Run inside `odoo-bin shell` (see isolation.sh): uninstall ISO_MODULES and check nothing of theirs is left.
# Only what belongs to these modules alone is checked: a field or model another installed module also declares stays.
import os

from odoo.tools.sql import column_exists, table_exists

names = os.environ["ISO_MODULES"].split(",")
Module = env["ir.module.module"]
Data = env["ir.model.data"].sudo()
print("installed:", sorted(Module.search([("name", "=like", "tk_iso%"), ("state", "=", "installed")]).mapped("name")))


def owned_only_by(model, records):
    """The records of ``model`` (ir.model / ir.model.fields) that have xml ids in these modules and no other."""
    data = Data.search([("model", "=", model), ("res_id", "in", records.ids)])
    shared = set(data.filtered(lambda d: d.module not in names).mapped("res_id"))
    return records.filtered(lambda record: record.id not in shared)


mine = Data.search([("module", "in", names), ("model", "in", ("ir.model", "ir.model.fields"))])
models = owned_only_by("ir.model", env["ir.model"].browse(mine.filtered(lambda d: d.model == "ir.model").mapped("res_id")))
fields = owned_only_by("ir.model.fields",
                       env["ir.model.fields"].browse(mine.filtered(lambda d: d.model == "ir.model.fields").mapped("res_id")))
tables = [env[model.model]._table for model in models if model.model in env and not env[model.model]._abstract]
columns = [(env[field.model]._table, field.name) for field in fields
           if field.store and field.ttype not in ("one2many", "many2many") and field.model in env
           and field.model not in models.mapped("model") and not env[field.model]._abstract]
relations = env["ir.model.relation"].search([("module.name", "in", names)]).mapped("name")
print(f"owned: {len(tables)} tables, {len(columns)} columns on other tables, {len(relations)} relation tables")

Module.search([("name", "in", names)]).button_immediate_uninstall()

cr = env.cr
cr.execute("SELECT name, state FROM ir_module_module WHERE name = ANY(%s) AND state != 'uninstalled'", [names])
problems = [f"module {name} is {state}" for name, state in cr.fetchall()]
problems += [f"table {table}" for table in tables + relations if table_exists(cr, table)]
problems += [f"column {table}.{column}" for table, column in columns if column_exists(cr, table, column)]
cr.execute("SELECT module, model, count(*) FROM ir_model_data WHERE module = ANY(%s) GROUP BY 1, 2", [names])
problems += [f"{count} {model} xml ids of {module}" for module, model, count in cr.fetchall()]
print("UNINSTALL", "OK" if not problems else "LEFT: " + "; ".join(problems))
