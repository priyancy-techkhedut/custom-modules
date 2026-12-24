/** Odoo 18 keeps a many2one value as [id, display_name] in the web client (19+: { id, display_name }). */
export function m2o(value) {
    if (!value) {
        return null;
    }
    return Array.isArray(value) ? { id: value[0], display_name: value[1] } : value;
}
