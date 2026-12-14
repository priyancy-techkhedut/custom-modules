/**
 * Phase 1 exit: a manager sets up a resort from scratch in the UI —
 * a property, a unit type and its first unit — only by clicking and typing.
 */
import { registry } from "@web/core/registry";
import { stepUtils } from "@web_tour/tour_utils";

const saveForm = [
    { content: "Save", trigger: ".o_form_button_save", run: "click" },
    { content: "Saved", trigger: ".o_form_saved" },
];

registry.category("web_tour.tours").add("tk_resort_setup_tour", {
    url: "/odoo",
    steps: () => [
        stepUtils.showAppsMenuItem(),
        {
            content: "Open the Resort app",
            trigger: '.o_app[data-menu-xmlid="tk_resort.tk_resort_menu_root"]',
            run: "click",
        },
        {
            content: "Open Configuration",
            trigger: 'button[data-menu-xmlid="tk_resort.tk_resort_menu_config"]',
            run: "click",
        },
        {
            content: "Open Properties",
            trigger: 'a[data-menu-xmlid="tk_resort.tk_resort_menu_properties"]',
            run: "click",
        },
        { content: "Properties loaded", trigger: ".o_breadcrumb:contains(Properties)" },
        { content: "New property", trigger: ".o-kanban-button-new", run: "click" },
        { content: "Property form open", trigger: '.o_form_view div[name="code"] input' },
        { content: "Property name", trigger: 'div[name="name"] input', run: "edit Treetop Retreat" },
        { content: "Property code", trigger: 'div[name="code"] input', run: "edit TTR" },
        { content: "City", trigger: 'div[name="city"] input', run: "edit Monteverde" },
        ...saveForm,
        {
            content: "Open Configuration again (Properties & Units)",
            trigger: 'button[data-menu-xmlid="tk_resort.tk_resort_menu_config"]',
            run: "click",
        },
        {
            content: "Open Unit Types",
            trigger: 'a[data-menu-xmlid="tk_resort.tk_resort_menu_unit_types"]',
            run: "click",
        },
        { content: "Unit Types loaded", trigger: ".o_breadcrumb:contains(Unit Types)" },
        { content: "New unit type", trigger: ".o-kanban-button-new", run: "click" },
        { content: "Unit type form open", trigger: '.o_form_view div[name="bed_setup"] input' },
        { content: "Type name", trigger: 'div[name="name"] input', run: "edit Canopy Treehouse" },
        { content: "Type code", trigger: 'div[name="code"] input', run: "edit CTH" },
        { content: "Bed setup", trigger: 'div[name="bed_setup"] input', run: "edit 1 King bed" },
        ...saveForm,
        { content: "Open its units", trigger: 'button[name="action_open_units"]', run: "click" },
        { content: "Units of the type loaded", trigger: ".o_breadcrumb:contains(Units)" },
        { content: "New unit", trigger: ".o_list_button_add", run: "click" },
        { content: "Unit form open", trigger: '.o_form_view div[name="floor"] input' },
        { content: "Unit name", trigger: 'div[name="name"] input', run: "edit CTH-1" },
        { content: "Floor", trigger: 'div[name="floor"] input', run: "edit Canopy" },
        ...saveForm,
        {
            content: "The unit belongs to the new type",
            trigger: 'div[name="unit_type_id"] input:value("Canopy Treehouse")',
        },
    ],
});
