/**
 * The Control Room: the master console of a property. A left menu of branches with their badges, a head (title,
 * search, property, theme), the branch's buttons, and the branch's screen; the Overview gathers the branches.
 *
 * The frame draws the shell; each screen is a component in the registry `tk_resort.control_room_branches`
 * (branches/<key>.js), given {payload, queue, data, branch}. One route, /tk_resort/control_room/data
 * (controllers/insight/control_room.py), sends everything for the open branch; /tk_resort/control_room/open turns a
 * click on a figure into the records behind it. Live: the server pings on the bus when stays, units or requests change
 * (the console reloads, at most every few seconds); a timer reloads anyway. The open branch is kept in the URL.
 */
import {
    Component,
    markup,
    onMounted,
    onWillStart,
    onWillUnmount,
    useExternalListener,
    proxy,
    useSubEnv,
    signal,
} from "@odoo/owl";
import { router } from "@web/core/browser/router";
import { formatCurrency } from "@web/core/currency";
import { _t } from "@web/core/l10n/translation";
import { rpc } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { useLayoutEffect } from "@web/owl2/utils";
import { useSetupAction } from "@web/search/action_hook";
import { CR_COMPONENTS, EmptyState } from "./components/components";
import { Icon } from "./components/icons";
import { countUp, delay, reducedMotion } from "./motion";
import { createTheme, MODES, PALETTES, readTokens } from "./theme";

export const branchRegistry = registry.category("tk_resort.control_room_branches");

const REFRESH = 30000;
const PING_DELAY = 3000;
const CHANNELS = ["tk_resort/control_room", "tk_resort/unit_status"];

/** "How numbers are made": every figure of the branches this user sees. */
export class TkControlRoomBook extends Component {
    static template = "tk_resort.CrBook";
    static props = { book: Array, thresholds: Object };

    sourceParts(text) {
        return String(text || "").split("`").map((part, index) => ({ text: part, code: index % 2 === 1 }))
            .filter((part) => part.text);
    }

    limits(entry) {
        const limits = entry.threshold && this.props.thresholds[entry.threshold];
        if (!limits) {
            return false;
        }
        return {
            text: limits.dir === "lower"
                ? _t("below %(watch)s watch, %(act)s act now", { watch: limits.warn, act: limits.bad })
                : _t("above %(watch)s watch, %(act)s act now", { watch: limits.warn, act: limits.bad }),
            src: limits.src,
        };
    }
}

export class TkControlRoom extends Component {
    static template = "tk_resort.ControlRoom";
    static components = { ...CR_COMPONENTS, Icon, EmptyState, TkControlRoomBook };
    static props = ["*"];

    setup() {
        this.actionService = useService("action");
        this.busService = useService("bus_service");
        this.rootRef = signal.ref();
        this.searchRef = signal.ref();
        this.popRef = signal.ref();
        this.MODES = MODES;
        this.PALETTES = PALETTES;
        const themeEngine = createTheme();
        this.themeEngine = themeEngine;
        this.theme = proxy(themeEngine.theme);
        const restored = this.props.state || {};
        const params = this.props.action?.params || {};
        this.state = proxy({
            data: null,
            branch: restored.branch || params.branch || router.current.branch || "overview",
            propertyId: restored.propertyId || params.property_id || false,
            menuOpen: false,
            themeOpen: false,
            pop: null,
            query: "",
            results: null,
            searching: false,
            updated: "",
            leaving: false, // the screen fades out while the next one loads
            loading: false, // the line along the top, when the next screen takes a moment
        });
        this.book = { entries: [], thresholds: {} };
        this.seq = 0;
        const self = this;
        useSubEnv({
            tkCr: {
                theme: themeEngine.theme,
                texts: { noChart: _t("The chart could not be drawn.") },
                get data() {
                    return self.state.data;
                },
                open: (spec) => this.open(spec),
                go: (key) => this.go(key),
                openBook: (key, el) => this.openBook(key, el),
                tokens: () => readTokens(this.rootRef()),
                format: (value, kind) => this.format(value, kind),
                money: (value) => this.format(value, "money"),
            },
        });
        useSetupAction({ getLocalState: () => ({ branch: this.state.branch, propertyId: this.state.propertyId }) });
        useExternalListener(window, "pointerdown", (ev) => this.onOutside(ev), { capture: true });
        useExternalListener(window, "resize", () => this.closePop());
        onWillStart(() => this.load({ book: true }));
        this.onPing = () => {
            clearTimeout(this.pingTimer);
            this.pingTimer = setTimeout(() => this.load({ quiet: true }), PING_DELAY);
        };
        for (const channel of CHANNELS) {
            this.busService.subscribe(channel, this.onPing);
        }
        this.busService.start();
        onMounted(() => {
            this.timer = setInterval(() => this.load({ quiet: true }), REFRESH);
        });
        useLayoutEffect(() => this.placePill());
        useLayoutEffect(
            () => countUp(this.rootRef()?.querySelector(".cr-view")),
            () => [this.viewKey]
        );
        useLayoutEffect(
            () => {
                if (this.state.pop) {
                    this.popRef()?.querySelector(".cr-pop-x")?.focus();
                }
            },
            () => [this.state.pop]
        );
        onWillUnmount(() => {
            for (const channel of CHANNELS) {
                this.busService.unsubscribe(channel, this.onPing);
            }
            clearInterval(this.timer);
            clearTimeout(this.pingTimer);
            clearTimeout(this.searchTimer);
            clearTimeout(this.themeTimer);
            themeEngine.destroy();
        });
    }

    // ------------------------------------------------------------------ data

    /** A route of the console, in the user's context (the companies of Odoo's switcher, the language). */
    call(route, params, silent = false) {
        return rpc(`/tk_resort/control_room/${route}`, { ...params, context: user.context }, { silent });
    }

    async load({ book = false, quiet = false } = {}) {
        const data = await this.fetchData({ book, quiet });
        if (data) {
            this.apply(data);
        }
    }

    /** The console of the branch and property in the state, or null when a newer load is on its way. */
    async fetchData({ book = false, quiet = false } = {}) {
        const seq = ++this.seq;
        const data = await this.call("data", { branch: this.state.branch, property_id: this.state.propertyId, book },
                                     quiet);
        return seq === this.seq ? data : null;
    }

    /** Another screen: the current one fades out while the next loads (a line runs if it takes a moment). */
    async changeScreen() {
        const motion = !reducedMotion();
        this.state.leaving = motion;
        const slow = setTimeout(() => (this.state.loading = true), 150);
        try {
            const [data] = await Promise.all([this.fetchData(), motion ? delay(180) : null]);
            if (data) {
                this.apply(data);
            }
        } finally {
            clearTimeout(slow);
            this.state.loading = false;
            this.state.leaving = false;
        }
    }

    apply(data) {
        if (data.book) {
            this.book = { entries: data.book, thresholds: data.thresholds || {} };
        }
        this.state.data = data;
        this.state.branch = data.branch;
        this.state.propertyId = data.property?.id || false;
        this.state.updated = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }

    get data() {
        return this.state.data;
    }

    /** One per screen shown (a branch of a property): a new one makes the screen enter. */
    get viewKey() {
        return `${this.data?.branch}:${this.data?.property?.id}`;
    }

    /** The menu's lime pill, under the open branch (it glides there; motion.scss). */
    placePill() {
        const list = this.rootRef()?.querySelector(".cr-nav-list");
        const pill = list?.querySelector(".cr-nav-ind");
        if (!pill) {
            return;
        }
        const active = list.querySelector(".cr-nav[aria-current='page']");
        list.classList.toggle("cr-glide", !!active);
        if (!active) {
            pill.style.opacity = "0";
            return;
        }
        pill.style.opacity = "1";
        pill.style.height = `${active.offsetHeight}px`;
        pill.style.transform = `translateY(${active.offsetTop}px)`;
        if (!list.classList.contains("cr-glide-ready")) {
            requestAnimationFrame(() => list.classList.add("cr-glide-ready")); // no glide from the top at first
        }
    }

    /** Colours cross-fade for half a second when the theme changes. */
    shiftTheme() {
        const root = this.rootRef();
        if (!root || reducedMotion()) {
            return;
        }
        root.classList.add("cr-theme-shift");
        clearTimeout(this.themeTimer);
        this.themeTimer = setTimeout(() => root.classList.remove("cr-theme-shift"), 500);
    }

    get currentEntry() {
        return this.data?.branches.find((b) => b.key === this.data.branch) || null;
    }

    get title() {
        const branch = this.data?.branch;
        if (branch === "numbers") {
            return _t("How numbers are made");
        }
        return this.currentEntry?.label || _t("Overview");
    }

    get subtitle() {
        const prop = this.data?.property;
        if (!prop) {
            return "";
        }
        const what = this.currentEntry?.sub || prop.name;
        return _t("%(what)s · %(date)s, business date", { what, date: prop.business_date_label });
    }

    get branchComponent() {
        const key = this.data?.branch;
        return key && key !== "numbers" && branchRegistry.contains(key) ? branchRegistry.get(key).component : null;
    }

    get branchProps() {
        return { payload: this.data.payload, queue: this.data.queue || [], data: this.data, branch: this.currentEntry };
    }

    get missingText() {
        return _t("This branch's screen is not installed yet: its figures arrive with it.");
    }

    get updatedText() {
        return _t("Live · updated at %(time)s", { time: this.state.updated });
    }

    badgeLabel(count) {
        return _t("%(count)s to look at", { count });
    }

    actNowLabel(count) {
        return _t("%(count)s to act on", { count });
    }

    format(value, kind) {
        if (value === null || value === undefined) {
            return "";
        }
        if (kind === "money") {
            return formatCurrency(value, this.data?.property?.currency?.id, { digits: [16, 0] });
        }
        if (kind === "pct") {
            return `${Math.round(value * 10) / 10}%`;
        }
        if (kind === "int") {
            return String(Math.round(value));
        }
        return String(Math.round(value * 10) / 10);
    }

    // ------------------------------------------------------------------ navigation

    async go(key) {
        this.state.menuOpen = false;
        this.closePop();
        if (key === this.state.branch && this.data?.branch === key) {
            this.rootRef()?.querySelector(".cr-main")?.scrollTo?.({ top: 0 });
            return;
        }
        this.state.branch = key;
        this.props.updateActionState?.({ branch: key });
        await this.changeScreen();
        this.rootRef()?.querySelector(".cr-main")?.scrollTo?.({ top: 0 });
    }

    async onProperty(ev) {
        this.state.propertyId = parseInt(ev.target.value, 10) || false;
        this.state.results = null;
        this.state.query = "";
        await this.changeScreen();
    }

    /**
     * Open what a row, a tile, a point of a chart or a button points at: a record {res_model, res_id}; the records
     * behind a figure {model, ids | domain}; an action with a domain {xmlid, domain}; an action by xmlid.
     */
    async open(spec) {
        if (!spec) {
            return;
        }
        this.closePop();
        if (spec.res_model && spec.res_id) {
            return this.actionService.doAction({
                type: "ir.actions.act_window", res_model: spec.res_model, res_id: spec.res_id,
                views: [[false, "form"]], target: "current",
            });
        }
        if (spec.model || (spec.xmlid && spec.domain)) {
            const action = await this.call("open", { spec });
            if (action.help) {
                action.help = markup(action.help); // the empty list's help is HTML, as /web/action/load gives it
            }
            return this.actionService.doAction(action);
        }
        if (spec.xmlid) {
            return this.actionService.doAction(spec.xmlid, {
                additionalContext: { default_property_id: this.state.propertyId, ...(spec.context || {}) },
            });
        }
    }

    openAction(button) {
        return this.open({ xmlid: button.xmlid, context: button.context });
    }

    openConfig() {
        return this.open({ xmlid: "tk_resort.tk_resort_config_settings_action" });
    }

    openMenu() {
        this.state.menuOpen = true;
    }

    closeMenu() {
        this.state.menuOpen = false;
    }

    // ------------------------------------------------------------------ the theme

    toggleTheme() {
        this.state.themeOpen = !this.state.themeOpen;
    }

    setMode(key) {
        this.shiftTheme();
        this.themeEngine.setChoice(key);
    }

    setPalette(key) {
        this.shiftTheme();
        this.themeEngine.setPalette(key);
    }

    // ------------------------------------------------------------------ how a figure is made (the "i")

    openBook(key, el) {
        const branch = this.data?.branch;
        const entries = this.book.entries;
        const entry = entries.find((e) => e.key === key && e.branch === branch)
            || entries.find((e) => e.key === key && e.branch === "overview")
            || entries.find((e) => e.key === key);
        if (!entry) {
            return;
        }
        const r = el.getBoundingClientRect();
        const width = Math.min(360, window.innerWidth - 32);
        const left = Math.max(12, Math.min(r.right - width, window.innerWidth - width - 12));
        const below = r.bottom + 8;
        const top = below + 260 > window.innerHeight ? Math.max(12, r.top - 268) : below;
        this.opener = el;
        this.state.pop = {
            entry, limits: this.bookLimits(entry),
            style: `left: ${left}px; top: ${top}px; width: ${width}px`,
        };
    }

    bookLimits(entry) {
        const limits = entry.threshold && this.book.thresholds[entry.threshold];
        if (!limits) {
            return false;
        }
        return limits.dir === "lower"
            ? _t("below %(watch)s watch, %(act)s act now", { watch: limits.warn, act: limits.bad })
            : _t("above %(watch)s watch, %(act)s act now", { watch: limits.warn, act: limits.bad });
    }

    sourceParts(text) {
        return String(text || "").split("`").map((part, index) => ({ text: part, code: index % 2 === 1 }))
            .filter((part) => part.text);
    }

    closePop() {
        if (this.state.pop) {
            this.state.pop = null;
            this.opener?.focus?.();
        }
    }

    // ------------------------------------------------------------------ search

    onSearchInput(ev) {
        this.state.query = ev.target.value;
        clearTimeout(this.searchTimer);
        const query = this.state.query.trim();
        if (query.length < 2) {
            this.state.results = null;
            return;
        }
        this.searchTimer = setTimeout(async () => {
            this.state.searching = true;
            const results = await this.call("search", { query, property_id: this.state.propertyId }, true);
            this.state.searching = false;
            if (this.state.query.trim() === query) {
                this.state.results = results;
            }
        }, 250);
    }

    onSearchKeydown(ev) {
        if (ev.key === "Escape") {
            this.state.results = null;
        } else if (ev.key === "Enter") {
            const first = this.state.results?.[0]?.results[0];
            if (first) {
                this.openResult(first);
            }
        }
    }

    openResult(result) {
        this.state.results = null;
        this.state.query = "";
        if (this.searchRef()) {
            this.searchRef().value = "";
        }
        return this.open({ res_model: result.model, res_id: result.id });
    }

    get noMatchText() {
        return _t("Nothing matches “%(query)s”.", { query: this.state.query.trim() });
    }

    // ------------------------------------------------------------------ closing what floats

    onOutside(ev) {
        const target = ev.target;
        if (this.state.themeOpen && !target.closest?.(".cr-theme-wrap")) {
            this.state.themeOpen = false;
        }
        if (this.state.pop && !target.closest?.(".cr-pop") && !target.closest?.(".cr-ibtn")) {
            this.state.pop = null;
        }
        if (this.state.results && !target.closest?.(".cr-search-wrap")) {
            this.state.results = null;
        }
    }

    onKeydown(ev) {
        if (ev.key === "Escape") {
            this.closePop();
            this.state.themeOpen = false;
            this.state.menuOpen = false;
            this.state.results = null;
        }
    }

    onScroll() {
        if (this.state.pop) {
            this.state.pop = null;
        }
    }
}

registry.category("actions").add("tk_resort.control_room", TkControlRoom);
