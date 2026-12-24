/**
 * The spa's day board, from tests/test_day_board_ui.py ("Board Bay": Tess Today booked on the business date, Tom
 * Tomorrow the next day): the day turns, a treatment is done from its card, the strip follows.
 */
import { registry } from "@web/core/registry";

registry.category("web_tour.tours").add("tk_resort_spa_day_board_tour", {
    steps: () => [
        { content: "The board opens on today", trigger: ".o_tk_day_strip .o_tk_day_rel_today" },
        { content: "Today's treatment", trigger: ".o_tk_day_card:contains('Tess Today') .o_tk_day_pill_confirmed" },
        { content: "A free room is a column", trigger: ".o_kanban_group:contains('Bay Orchid')" },
        { content: "The room's free time", trigger: ".o_tk_day_person:contains('Bay Lotus') small:contains('Free')" },
        { content: "The next day", trigger: ".o_tk_day_nav button[aria-label='Next day']", run: "click" },
        { content: "It says tomorrow", trigger: ".o_tk_day_rel:contains('Tomorrow')" },
        { content: "Tomorrow's treatment", trigger: ".o_tk_day_card:contains('Tom Tomorrow')" },
        { content: "Not today's", trigger: ".o_kanban_renderer:not(:has(.o_tk_day_card:contains('Tess Today')))" },
        { content: "Back to today", trigger: ".o_tk_day_nav .o_tk_day_today", run: "click" },
        { content: "Done", trigger: ".o_tk_day_card:contains('Tess Today') button:contains('Done')", run: "click" },
        { content: "The card says so", trigger: ".o_tk_day_card:contains('Tess Today') .o_tk_day_pill_done" },
        { content: "And the strip", trigger: ".o_tk_day_state_done b:contains('1')" },
    ],
});
