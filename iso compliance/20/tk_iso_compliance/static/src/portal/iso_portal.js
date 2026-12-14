/**
 * ISO portal and auditor pages, small helpers that only add to a page that works without them:
 * - the corrective action answer: the stepper marks each step done as soon as its box is filled in;
 * - the auditor's evidence page: the All / Ready / Partial / Gap buttons show only those clauses;
 * - the website complaint form (see complaintForm) and the soft motion of every ISO page (see softMotion).
 */
function setUp() {
    for (const form of document.querySelectorAll(".o_tk_iso_portal .o_tkp_answer")) {
        const steps = [...form.querySelectorAll(".o_tkp_stepper li[data-step]")];
        const refresh = () => {
            let current = false;
            for (const step of steps) {
                const box = document.getElementById(step.dataset.step);
                const done = Boolean(box && box.value.trim());
                step.classList.toggle("o_tkp_done", done);
                step.classList.toggle("o_tkp_now", !done && !current);
                current = current || !done;
            }
        };
        form.addEventListener("input", refresh);
        refresh();
    }
    for (const page of document.querySelectorAll(".o_tk_iso_evidence")) {
        const buttons = [...page.querySelectorAll(".o_tkp_filter")];
        for (const button of buttons) {
            button.addEventListener("click", () => {
                const filter = button.dataset.filter;
                for (const other of buttons) {
                    other.setAttribute("aria-pressed", other === button ? "true" : "false");
                }
                for (const chapter of page.querySelectorAll(".o_tkp_chapter")) {
                    let shown = 0;
                    for (const row of chapter.querySelectorAll(".o_tkp_clause_row")) {
                        const visible = filter === "all" || row.dataset.readiness === filter;
                        row.hidden = !visible;
                        shown += visible ? 1 : 0;
                    }
                    chapter.classList.toggle("o_tkp_empty", !shown);
                }
            });
        }
    }
    for (const form of document.querySelectorAll(".o_tk_iso_complaint_form")) {
        complaintForm(form);
    }
    softMotion();
}

/**
 * Soft motion (Settings > ISO > Look > Soft Motion, sent as --tki-motion on the page root): the page's parts rise in
 * one after another. Nothing moves for visitors who ask their device for less motion, nor in the website editor.
 */
const PARTS = [
    ".o_tkp_hero > *", ".o_tkp_main > *", ".o_tkp_side > *", ".o_tkp_report > *", ".o_tkp_next_steps li",
    ".o_tkp_page .container > .o_tkp_card", ".o_tkp_page .container > .o_tkp_promise", ".o_tkp_topic",
    ".o_tkp_chapter", ".o_tkp_cover > *",
].join(", ");

function softMotion() {
    const still = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ||
        document.body.classList.contains("editor_enable");
    for (const root of document.querySelectorAll(".o_tk_iso_portal")) {
        if (still || getComputedStyle(root).getPropertyValue("--tki-motion").trim() === "0") {
            continue;
        }
        [...root.querySelectorAll(PARTS)].forEach((part, index) => {
            part.classList.add("o_tkp_reveal");
            part.style.setProperty("--tkp-i", String(Math.min(index, 12)));
        });
        root.classList.add("o_tkp_anim");
    }
}

/**
 * The website complaint form: a section's number turns into a tick once its required boxes are filled in, the drop
 * zone lights up while files are dragged over it and lists the chosen files, and Send shows that it is working (a
 * second click would send the complaint twice).
 */
function complaintForm(form) {
    const sections = [...form.querySelectorAll(".o_tkp_section")];
    const refresh = () => {
        for (const section of sections) {
            const required = [...section.querySelectorAll("[required]")];
            const files = section.querySelector("input[type=file]");
            const done = required.length ? required.every((box) => box.checkValidity() && box.value.trim())
                : Boolean(files?.files.length);
            section.classList.toggle("o_tkp_done", done);
        }
    };
    form.addEventListener("input", refresh);
    form.addEventListener("change", refresh);
    refresh();

    const drop = form.querySelector(".o_tkp_drop");
    const input = drop?.querySelector("input[type=file]");
    if (drop && input) {
        const list = document.createElement("div");
        list.className = "o_tkp_files";
        drop.after(list);
        const showFiles = () => {
            list.replaceChildren(...[...input.files].map((file) => {
                const chip = document.createElement("span");
                chip.className = "o_tkp_chip";
                chip.textContent = file.name;
                return chip;
            }));
        };
        input.addEventListener("change", showFiles);
        for (const type of ["dragenter", "dragover"]) {
            drop.addEventListener(type, () => drop.classList.add("o_tkp_drag"));
        }
        for (const type of ["dragleave", "drop"]) {
            drop.addEventListener(type, () => drop.classList.remove("o_tkp_drag"));
        }
        showFiles();
    }

    form.addEventListener("submit", () => {
        const send = form.querySelector("button[type=submit]");
        if (send) {
            // after the browser has taken the click: a disabled button would not be sent
            setTimeout(() => {
                send.disabled = true;
                send.classList.add("o_tkp_busy");
            });
        }
    });
}

if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", setUp);
} else {
    setUp();
}
