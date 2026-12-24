import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";

import { base64Blob, downloadFile, GanttNeoAction } from "@tk_gantt_neo/action/gantt_neo_action";

const EXCHANGE = {
    mspdi: { method: "gantt_neo_export_mspdi", type: "application/xml", label: () => _t("MS Project XML") },
    ical: { method: "gantt_neo_export_ical", type: "text/calendar", label: () => _t("Milestones (iCal)") },
};

/** MS Project XML and iCalendar come from the server; the import opens its own screen. */
patch(GanttNeoAction.prototype, {
    async export(kind, options = {}) {
        const exchange = EXCHANGE[kind];
        if (!exchange) {
            return super.export(kind, options);
        }
        if (this.state.exporting) {
            return;
        }
        this.state.exporting = true;
        this.state.exported = "";
        try {
            const file = await this.orm.call("tk.gantt.exchange", exchange.method, [this.state.projectId]);
            downloadFile(file.filename, base64Blob(file.data, exchange.type));
            this.state.exported = kind;
            this.announce(_t("Exported: %s", exchange.label()));
        } catch (error) {
            this.notification.add(error.data?.message || error.message || String(error),
                                  { title: _t("The export failed"), type: "danger" });
        } finally {
            this.state.exporting = false;
        }
    },

    openImport() {
        return this.actionService.doAction("tk_gantt_neo_exchange.tk_gantt_exchange_import_action");
    },
});
