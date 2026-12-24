/**
 * The camera, a guide frame for the two (or three) MRZ lines, and the reader running on the frames until two
 * readings agree. Needs HTTPS (or localhost) for the camera.
 */
import { Component, onMounted, onWillUnmount, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { createMrzWorker, loadMrzLibs, mrzToCard, readMrz } from "@tk_resort/frontdesk/checkin/mrz/mrz_reader";

export class MrzScanner extends Component {
    static template = "tk_resort.MrzScanner";
    static props = { libBase: String, onResult: Function, onClose: Function, closeLabel: { type: String, optional: true } };

    setup() {
        this.videoRef = useRef("video");
        this.state = useState({ status: "starting", message: "" });
        this.stopped = false;
        this.last = null;
        onMounted(() => this.start());
        onWillUnmount(() => this.stop());
    }

    async start() {
        try {
            this.stream = await navigator.mediaDevices.getUserMedia({
                audio: false, video: { facingMode: "environment", width: { ideal: 1920 }, height: { ideal: 1080 } },
            });
        } catch {
            this.state.status = "error";
            this.state.message = _t("The camera is not available. Type the details in instead.");
            return;
        }
        if (this.stopped) {
            return this.stop();
        }
        const video = this.videoRef.el;
        video.srcObject = this.stream;
        await video.play();
        this.state.status = "loading";
        await loadMrzLibs(this.props.libBase);
        this.worker = await createMrzWorker(this.props.libBase);
        this.state.status = "reading";
        this.loop();
    }

    async loop() {
        const video = this.videoRef.el;
        while (!this.stopped) {
            const w = video.videoWidth;
            const h = video.videoHeight;
            if (w && h) {
                const rect = { x: Math.round(w * 0.05), y: Math.round(h * 0.55), w: Math.round(w * 0.9), h: Math.round(h * 0.35) };
                const reading = await readMrz(this.worker, video, rect);
                if (this.stopped) {
                    return;
                }
                if (reading.ok) {
                    const key = reading.lines.join("\n");
                    if (key === this.last) {
                        this.stop();
                        return this.props.onResult(mrzToCard(reading.result));
                    }
                    this.last = key;
                }
            }
            await new Promise((resolve) => setTimeout(resolve, 120));
        }
    }

    stop() {
        this.stopped = true;
        for (const track of this.stream?.getTracks() || []) {
            track.stop();
        }
        this.worker?.terminate();
        this.worker = null;
    }

    close() {
        this.stop();
        this.props.onClose();
    }
}
