/**
 * The nonconformity board: Odoo's kanban by status with tiles of the day above the cards. Each tile is one of the
 * view's search filters of the same name: a click turns it on or off. The counts are the open nonconformities the
 * user may see (get_tk_iso_board), so they do not change while filters are on.
 */
import { Component, onPatched, onWillStart, onWillUnmount, status, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { KanbanRenderer } from "@web/views/kanban/kanban_renderer";
import { kanbanView } from "@web/views/kanban/kanban_view";
import { bindMethods } from "@tk_iso_compliance/fields/bind_methods";

export class IsoBoardStrip extends Component {
    static template = "tk_iso_compliance.BoardStrip";
    static props = { tiles: true, onTile: true };
}

export class IsoNcBoardRenderer extends KanbanRenderer {
    static template = "tk_iso_compliance.NcBoardRenderer";
    static components = { ...KanbanRenderer.components, IsoBoardStrip };

    setup() {
        bindMethods(this);
        super.setup(...arguments);
        this.orm = useService("orm");
        this.board = useState({ tiles: [] });
        onWillStart(() => this.loadBoard());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                clearTimeout(this.boardTimer);
                this.boardTimer = setTimeout(() => this.loadBoard(), 250);
            }
        });
        onWillUnmount(() => clearTimeout(this.boardTimer));
    }

    /** What the counts depend on: the cards and their last change. */
    signature() {
        const list = this.props.list;
        const records = list.isGrouped ? list.groups.flatMap((group) => group.list.records) : list.records;
        return JSON.stringify(records.map((record) => [record.resId, record.data.write_date]));
    }

    async loadBoard() {
        this.loaded = this.signature();
        const result = await this.orm.call(this.props.list.resModel, "get_tk_iso_board", []);
        if (status(this) !== "destroyed") {
            this.board.tiles = result.tiles;
        }
    }

    filterOf(name) {
        return this.env.searchModel?.getSearchItems((item) => item.type === "filter" && item.name === name)[0];
    }

    get tiles() {
        return this.board.tiles.map((tile) => {
            const filter = this.filterOf(tile.filter);
            return { ...tile, filterId: filter?.id, active: Boolean(filter?.isActive) };
        });
    }

    toggleTile(tile) {
        if (tile.filterId) {
            this.env.searchModel.toggleSearchItem(tile.filterId);
        }
    }
}

registry.category("views").add("tk_iso_nc_board", {
    ...kanbanView,
    Renderer: IsoNcBoardRenderer,
});
