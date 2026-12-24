import { patch } from "@web/core/utils/patch";

import { GanttNeoAction } from "@tk_gantt_neo/action/gantt_neo_action";

/** The AI wizard for the project on screen; a new report opens when it is written. */
patch(GanttNeoAction.prototype, {
    openAi() {
        return this.actionService.doAction("tk_gantt_neo_ai.tk_gantt_ai_wizard_action", {
            additionalContext: { default_project_id: this.state.projectId },
        });
    },
});
