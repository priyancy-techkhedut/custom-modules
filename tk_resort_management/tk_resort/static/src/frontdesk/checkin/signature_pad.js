/** A signature drawn with a finger or a stylus; gives a PNG (data URL) or null when nothing is drawn. */
import { Component, onMounted, proxy, signal } from "@odoo/owl";

export class SignaturePad extends Component {
    static template = "tk_resort.SignaturePad";
    static props = { onChange: Function };

    setup() {
        this.canvasRef = signal.ref();
        this.drawing = false;
        this.state = proxy({ empty: true });  // "Sign here" until something is drawn
        onMounted(() => this.resize());
    }

    resize() {
        const canvas = this.canvasRef();
        const ratio = window.devicePixelRatio || 1;
        canvas.width = canvas.offsetWidth * ratio;
        canvas.height = canvas.offsetHeight * ratio;
        const ctx = canvas.getContext("2d");
        ctx.scale(ratio, ratio);
        ctx.lineWidth = 2.5;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.strokeStyle = "#12343b";
    }

    point(ev) {
        const box = this.canvasRef().getBoundingClientRect();
        return [ev.clientX - box.left, ev.clientY - box.top];
    }

    onDown(ev) {
        ev.preventDefault();
        try {
            this.canvasRef().setPointerCapture(ev.pointerId);
        } catch {
            // not a real pointer (some styluses, tests): drawing works without capture
        }
        this.drawing = true;
        const ctx = this.canvasRef().getContext("2d");
        ctx.beginPath();
        ctx.moveTo(...this.point(ev));
    }

    onMove(ev) {
        if (!this.drawing) {
            return;
        }
        const ctx = this.canvasRef().getContext("2d");
        ctx.lineTo(...this.point(ev));
        ctx.stroke();
        if (this.state.empty) {
            this.state.empty = false;
        }
    }

    onUp() {
        if (this.drawing) {
            this.drawing = false;
            this.props.onChange(this.state.empty ? null : this.canvasRef().toDataURL("image/png"));
        }
    }

    clear() {
        const canvas = this.canvasRef();
        canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
        this.state.empty = true;
        this.props.onChange(null);
    }
}
