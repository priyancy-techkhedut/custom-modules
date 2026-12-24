/**
 * The passport reader's field test (staff): pick the document and the light, Start, hold the document under the
 * camera; when it reads (or you give up), say whether it was right. Each trial keeps the outcome and the time
 * only. The pass bar: 90 % read correctly within 10 seconds.
 */
import { Component, onWillUnmount, useState } from "@odoo/owl";
import { session } from "@web/session";
import { useService } from "@web/core/utils/hooks";
import { MrzScanner } from "@tk_resort/frontdesk/checkin/mrz_scanner";

export class MrzTrialApp extends Component {
    static template = "tk_resort.MrzTrialApp";
    static components = { MrzScanner };
    static props = ["*"];

    setup() {
        this.orm = useService("orm");
        this.config = session.tk_checkin || {};
        this.state = useState({
            kind: "passport", light: "good", scanning: false, reading: null, seconds: 0,
            summary: this.config.summary || { count: 0, in_time_rate: 0, wrong: 0, median_seconds: 0, passed: false },
        });
        onWillUnmount(() => clearInterval(this.clock));
    }

    start() {
        this.state.reading = null;
        this.state.seconds = 0;
        this.startedAt = performance.now();
        this.state.scanning = true;
        clearInterval(this.clock);
        this.clock = setInterval(() => {
            this.state.seconds = (performance.now() - this.startedAt) / 1000;
        }, 100);
    }

    onResult(fields) {
        clearInterval(this.clock);
        this.state.seconds = (performance.now() - this.startedAt) / 1000;
        this.state.scanning = false;
        this.state.reading = fields;
    }

    giveUp() {
        clearInterval(this.clock);
        this.state.scanning = false;
        return this.save("not_read");
    }

    async save(result) {
        const seconds = this.state.reading || result === "not_read" ? this.state.seconds : 0;
        this.state.summary = await this.orm.call("tk.resort.mrz.trial", "tk_record", [
            this.state.kind, this.state.light, result, Number(seconds.toFixed(1)), navigator.userAgent,
        ]);
        this.state.reading = null;
    }
}
