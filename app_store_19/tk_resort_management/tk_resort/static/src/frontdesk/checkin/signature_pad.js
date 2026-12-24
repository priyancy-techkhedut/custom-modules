/** A signature drawn with a finger or a stylus; gives a PNG (data URL) or null when nothing is drawn. */
import { Component, onMounted, useRef, useState } from "@odoo/owl";

export class SignaturePad extends Component {
    static template = "tk_resort.SignaturePad";
    static props = { onChange: Function };

    setup() {
        this.canvasRef = useRef("canvas");
        this.drawing = false;
        this.state = useState({ empty: true });  // "Sign here" until something is drawn
        onMounted(() => this.resize());
    }

    resize() {
        const canvas = this.canvasRef.el;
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
        const box = this.canvasRef.el.getBoundingClientRect();
        return [ev.clientX - box.left, ev.clientY - box.top];
    }

    onDown(ev) {
        ev.preventDefault();
        try {
            this.canvasRef.el.setPointerCapture(ev.pointerId);
        } catch {
            // not a real pointer (some styluses, tests): drawing works without capture
        }
        this.drawing = true;
        const ctx = this.canvasRef.el.getContext("2d");
        ctx.beginPath();
        ctx.moveTo(...this.point(ev));
    }

    onMove(ev) {
        if (!this.drawing) {
            return;
        }
        const ctx = this.canvasRef.el.getContext("2d");
        ctx.lineTo(...this.point(ev));
        ctx.stroke();
        if (this.state.empty) {
            this.state.empty = false;
        }
    }

    onUp() {
        if (this.drawing) {
            this.drawing = false;
            this.props.onChange(this.state.empty ? null : this.canvasRef.el.toDataURL("image/png"));
        }
    }

    clear() {
        const canvas = this.canvasRef.el;
        canvas.getContext("2d").clearRect(0, 0, canvas.width, canvas.height);
        this.state.empty = true;
        this.props.onChange(null);
    }
}
