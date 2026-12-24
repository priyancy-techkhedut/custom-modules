/**
 * The desk's board of guest requests: a card dragged to In Progress is started, dragged back to New it is
 * refused (the request's rules), Done from the card folds it away and counts in the strip; the strip's Late
 * pill filters the board. Data comes from tests/test_request_board.py ("Board Taxi", "Board Towels").
 */
import { registry } from "@web/core/registry";

const card = (column, text) => `.o_tk_rq_col_${column} .o_tk_rq_card:contains('${text}')`;

registry.category("web_tour.tours").add("tk_resort_request_board_tour", {
    steps: () => [
        { content: "The strip", trigger: ".o_tk_rq_summary .o_tk_rq_fact_late" },
        { content: "Drag the taxi to In Progress", trigger: card("new", "Board Taxi"), run: "drag_and_drop(.o_tk_rq_col_in_progress)" },
        { content: "Started", trigger: card("in_progress", "Board Taxi") },
        { content: "Drag it back to New", trigger: card("in_progress", "Board Taxi"), run: "drag_and_drop(.o_tk_rq_col_new)" },
        { content: "Refused", trigger: ".modal:contains('does not go back to New')" },
        { content: "Close the message", trigger: ".modal .modal-footer .btn-primary", run: "click" },
        { content: "Still in progress", trigger: `body:not(:has(.modal)) ${card("in_progress", "Board Taxi")}` },
        { content: "Done, from the card", trigger: `${card("in_progress", "Board Taxi")} button[name='action_done']`, run: "click" },
        { content: "Folded away", trigger: "body:not(:has(.o_tk_rq_card:contains('Board Taxi')))" },
        { content: "Counted as done today", trigger: ".o_tk_rq_fact_done:not(.o_tk_rq_zero)" },
        { content: "Start the towels, from the card", trigger: `${card("new", "Board Towels")} button[name='action_start']`, run: "click" },
        { content: "Started", trigger: card("in_progress", "Board Towels") },
        { content: "Only the late ones", trigger: ".o_tk_rq_fact_late[aria-pressed='false']", run: "click" },
        { content: "The board is filtered", trigger: ".o_searchview_facet:contains('Late')" },
        { content: "The pill says so", trigger: ".o_tk_rq_fact_late[aria-pressed='true']" },
    ],
});
