import { registry } from "@web/core/registry";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";
import { Component } from "@odoo/owl";

import { EvmSCurve } from "@tk_gantt_neo/components/scurve/scurve";

/** <widget name="tk_evm_scurve"/> on the project form. */
export class EvmSCurveWidget extends Component {
    static template = "tk_gantt_neo.EvmSCurveWidget";
    static components = { EvmSCurve };
    static props = { ...standardWidgetProps };
}

registry.category("view_widgets").add("tk_evm_scurve", { component: EvmSCurveWidget });
