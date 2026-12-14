import { registry } from "@web/core/registry";

// Phase 4 on the portal: a customer files a complaint, then, as a supplier of ours, answers a corrective
// action request. Every write goes through the portal routes (F5).
registry.category("web_tour.tours").add("tk_iso_phase4_portal_tour", {
    url: "/my",
    steps: () => [
        {
            content: "Open the complaints card",
            trigger: ".o_portal_index_card a[href='/my/iso/complaints']",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "Start a new complaint",
            trigger: "a[href='/my/iso/complaints/new']",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "Subject",
            trigger: "form.o_tk_iso_portal_form input[name='subject']",
            run: "edit Wrong colour on the frames",
        },
        {
            content: "What happened",
            trigger: "form.o_tk_iso_portal_form textarea[name='description']",
            run: "edit RAL 5010 delivered instead of RAL 5015.",
        },
        {
            content: "Send",
            trigger: "form.o_tk_iso_portal_form button[type='submit']",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "The complaint page shows the new complaint",
            trigger: ".card-header h4:contains('Wrong colour on the frames')",
        },
        {
            content: "Go to the corrective action requests",
            trigger: "body",
            run: "goToUrl /my/iso/scars",
            expectUnloadPage: true,
        },
        {
            content: "Open the request",
            trigger: "a:contains('SCAR/')",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "Containment",
            trigger: "textarea[name='supplier_containment']",
            run: "edit All 40 parts in stock sorted; 3 rejected.",
        },
        {
            content: "Root cause",
            trigger: "textarea[name='supplier_root_cause']",
            run: "edit Mould temperature drifted on the night shift.",
        },
        {
            content: "Corrective actions",
            trigger: "textarea[name='supplier_actions']",
            run: "edit Temperature alarm added to the mould, by Friday.",
        },
        {
            content: "Send the answer",
            trigger: "button[type='submit']:contains('Send the answer')",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "We thank the supplier",
            trigger: ".alert-success:contains('your answer was sent')",
        },
    ],
});
