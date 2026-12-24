import { Component } from "@odoo/owl";
import { useDateTimePicker } from "@web/core/datetime/datetime_hook";
import { DateTimeInput } from "@web/core/datetime/datetime_input";
import { omit } from "@web/core/utils/objects";

/**
 * Odoo 18's DateTimeInput with the `class` and `disabled` props Odoo 19 added: the same
 * input and picker, so the inspector's template is the one of Gantt Master for 19.
 */
const OWN_PROPS = ["class", "disabled", "format", "id", "onApply", "onChange", "placeholder"];

export class GanttDateTimeInput extends Component {
    static props = {
        ...DateTimeInput.props,
        class: { type: String, optional: true },
        disabled: { type: Boolean, optional: true },
    };
    static template = "tk_gantt_neo.DateTimeInput";

    setup() {
        const props = () => this.props;
        useDateTimePicker({
            format: this.props.format,
            get pickerProps() {
                return omit(props(), ...OWN_PROPS);
            },
            onApply: (...args) => this.props.onApply?.(...args),
            onChange: (...args) => this.props.onChange?.(...args),
        });
    }
}
