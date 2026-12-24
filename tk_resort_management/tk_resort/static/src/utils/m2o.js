/**
 * A many2one value in `record.data` is an object {id, display_name} in Odoo 19 and an array [id, name] in Odoo 18
 * (false when empty). These read both, so the screens work in either.
 */
export function m2oId(value) {
    if (Array.isArray(value)) {
        return value[0];
    }
    return value ? value.id : false;
}

export function m2oName(value) {
    if (Array.isArray(value)) {
        return value[1];
    }
    return value ? value.display_name : "";
}
