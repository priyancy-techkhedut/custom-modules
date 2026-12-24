import { _t } from "@web/core/l10n/translation";
import { user } from "@web/core/user";

/**
 * The Odoo user's language as a browser locale ("ar-001", "fr-BE"): dates and numbers on the
 * chart, in the table and in the panels follow it, as Odoo's own fields do. Not the browser's
 * language, which can differ (Phase 7, RTL pass).
 */
export function userLocale() {
    return user.lang || undefined;
}

/** The letters before week and quarter numbers on the ruler ("W12", "Q3"), translated. */
export function timeWords() {
    return { week: _t("W"), quarter: _t("Q") };
}
