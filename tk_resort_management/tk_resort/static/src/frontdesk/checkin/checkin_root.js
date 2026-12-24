/** Starts the self check-in app on its own page (kiosk or online check-in): nothing else of Odoo is loaded. */
import { whenReady } from "@odoo/owl";
import { mountComponent } from "@web/env";
import { session } from "@web/session";
import { CheckinApp } from "@tk_resort/frontdesk/checkin/checkin_app";
import { MrzTrialApp } from "@tk_resort/frontdesk/checkin/mrz_trial_app";

whenReady(() => mountComponent(session.tk_checkin?.mode === "mrz_test" ? MrzTrialApp : CheckinApp, document.body));
