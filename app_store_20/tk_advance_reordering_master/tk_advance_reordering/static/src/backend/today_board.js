/**
 * Advance Reordering > Today: Odoo's list with a strip of tiles above it, as in the approved demo.
 * Each tile is one of the view's search filters (Order now, Runs out before delivery, Too much stock, Waiting for
 * review): a click shows only that one. Counts come from tk.reorder.profile.get_today_strip.
 */
import { Component, onPatched, onWillStart, onWillUnmount, proxy, status, t, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { listView } from "@web/views/list/list_view";
import { ListRenderer } from "@web/views/list/list_renderer";

export class TodayStrip extends Component {
    static template = "tk_advance_reordering.TodayStrip";
    props = useProps({ tiles: t.any(), onTile: t.any() });
}

export class TodayRenderer extends ListRenderer {
    static template = "tk_advance_reordering.TodayRenderer";
    static components = { ...ListRenderer.components, TodayStrip };

    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
        this.strip = proxy({ tiles: [] });
        onWillStart(() => this.loadStrip());
        onPatched(() => {
            if (this.signature() !== this.loaded) {
                clearTimeout(this.stripTimer);
                this.stripTimer = setTimeout(() => this.loadStrip(), 250);
            }
        });
        onWillUnmount(() => clearTimeout(this.stripTimer));
    }

    signature() {
        return JSON.stringify([this.props.list.domain, this.props.list.count]);
    }

    async loadStrip() {
        this.loaded = this.signature();
        const tiles = await this.orm.call("tk.reorder.profile", "get_today_strip", []);
        if (status(this) !== "destroyed") {
            this.strip.tiles = tiles;
        }
    }

    filterOf(name) {
        return this.env.searchModel?.getSearchItems((item) => item.type === "filter" && item.name === name)[0];
    }

    get tiles() {
        return this.strip.tiles.map((tile) => {
            const filter = this.filterOf(tile.filter);
            return { ...tile, filterId: filter?.id, active: Boolean(filter?.isActive) };
        });
    }

    /** One tile at a time: the others are switched off. */
    toggleTile(tile) {
        const search = this.env.searchModel;
        if (!tile.filterId || !search) {
            return;
        }
        for (const other of this.tiles) {
            if (other.active && other.filterId !== tile.filterId) {
                search.toggleSearchItem(other.filterId);
            }
        }
        if (!tile.active) {
            search.toggleSearchItem(tile.filterId);
        }
    }
}

registry.category("views").add("tk_reorder_today", { ...listView, Renderer: TodayRenderer });
