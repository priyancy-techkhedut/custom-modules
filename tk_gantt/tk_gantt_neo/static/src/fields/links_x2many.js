import { registry } from "@web/core/registry";
import { X2ManyField, x2ManyField } from "@web/views/fields/x2many/x2many_field";

/**
 * Predecessors / Successors on the task form. A sub-task (or any task) added in this same form exists
 * only once the form is saved, so it cannot be picked as a predecessor before: "Add a line" saves the
 * task first.
 */
export class GanttLinksX2ManyField extends X2ManyField {
    async onAdd(params = {}) {
        const record = this.props.record;
        if (record.isNew || (await record.isDirty())) {
            const saved = await record.save();
            if (!saved) {
                return;
            }
        }
        return super.onAdd(params);
    }
}

registry.category("fields").add("tk_gantt_links", { ...x2ManyField, component: GanttLinksX2ManyField });
