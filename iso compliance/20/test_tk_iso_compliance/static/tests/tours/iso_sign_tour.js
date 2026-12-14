import { registry } from "@web/core/registry";

// Closing a record asks for a signature: reason, login and password typed in the wizard.
registry.category("web_tour.tours").add("tk_iso_sign_tour", {
    steps: () => [
        {
            content: "Close the record",
            trigger: 'button[name="action_close"]',
            run: "click",
        },
        {
            content: "Give the reason",
            trigger: '.modal .o_field_widget[name="reason"] textarea',
            run: "edit Checked in the browser",
        },
        {
            content: "Type the login",
            trigger: '.modal .o_field_widget[name="login"] input',
            run: "edit admin",
        },
        {
            content: "Type the password",
            trigger: '.modal .o_field_widget[name="password"] input',
            run: "edit admin",
        },
        {
            content: "Sign",
            trigger: '.modal button[name="action_sign"]',
            run: "click",
        },
        {
            content: "The wizard closes and the reopen button appears",
            trigger: 'body:not(:has(.modal)) button[name="action_iso_reopen"]',
        },
    ],
});
