import { _t } from "@web/core/l10n/translation";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { useBus } from "@web/core/utils/hooks";
import { Component, useRef } from "@odoo/owl";

import { ZOOM_LEVELS } from "@tk_gantt_neo/utils/time_scale";

const ZOOM_LABELS = {
    hour: _t("Hours"),
    day: _t("Days"),
    week: _t("Weeks"),
    month: _t("Months"),
    quarter: _t("Quarters"),
    year: _t("Years"),
};

/** Project, zoom, display toggles, theme. */
export class GanttNeoToolbar extends Component {
    static template = "tk_gantt_neo.GanttNeoToolbar";
    static components = { Dropdown, DropdownItem };
    static props = ["gantt", "state"];

    setup() {
        this.findRef = useRef("find");
        useBus(this.props.gantt.bus, "find", () => {
            this.findRef.el?.focus();
            this.findRef.el?.select();
        });
    }

    /** "saving" while edits are on their way, "saved" once the server has them all. */
    get savingState() {
        const state = this.props.state;
        if (state.pending) {
            return "saving";
        }
        return state.writes ? "saved" : "";
    }

    onLinkClick() {
        const gantt = this.props.gantt;
        if (this.props.state.linkFrom) {
            gantt.cancelLinkMode();
        } else {
            gantt.startLinkMode();
            gantt.focusChart();
        }
    }

    onFindKeydown(ev) {
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.props.gantt.find(ev.target.value);
        } else if (ev.key === "Escape") {
            ev.target.value = "";
            this.props.gantt.focusChart();
        }
    }

    get zoomLevels() {
        return ZOOM_LEVELS.map((level) => ({ key: level.key, label: ZOOM_LABELS[level.key] }));
    }

    get toggles() {
        const state = this.props.state;
        return [
            { name: "showCritical", code: "critical", label: _t("Critical Path"), icon: "fa-bolt", active: state.showCritical },
            { name: "showLinks", code: "links", label: _t("Links"), icon: "fa-share-alt", active: state.showLinks },
            { name: "showBaseline", code: "baseline", label: _t("Baseline"), icon: "fa-flag-checkered", active: state.showBaseline },
            { name: "showFloat", code: "float", label: _t("Float"), icon: "fa-arrows-h", active: state.showFloat },
            { name: "showWorkload", code: "workload", label: _t("Workload"), icon: "fa-bar-chart", active: state.showWorkload },
            { name: "showDriving", code: "driving", label: _t("Driving Path"), icon: "fa-code-fork", active: state.showDriving },
        ];
    }

    get themes() {
        return this.props.gantt.themes;
    }

    onProjectChange(ev) {
        this.props.gantt.setProject(Number(ev.target.value));
    }

    onThemeChange(ev) {
        this.props.gantt.setTheme(Number(ev.target.value) || false);
    }
}
