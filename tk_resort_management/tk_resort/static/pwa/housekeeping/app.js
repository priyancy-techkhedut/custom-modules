/*
 * Resort housekeeping staff app (PWA). Copyright TechKhedut, OPL-1.
 *
 * The tasks of the day are cached on the phone (IndexedDB); every action goes to a queue first, is shown at
 * once, and is sent to the server in order as soon as there is a connection. The server applies each action
 * idempotently, so sending twice is harmless.
 */
(() => {
    "use strict";

    const API = { tasks: "/tk_resort/hk/api/tasks", sync: "/tk_resort/hk/api/sync", report: "/tk_resort/hk/api/report" };
    const root = document.getElementById("hk-app");
    // the hotels this person works at, with their logos (in the page: the header shows them offline too)
    const HOTELS = JSON.parse(root.dataset.hotels || "[]");
    const HOTEL_KEY = "tk_resort_hk_hotel";
    const L = {};
    for (const label of document.querySelectorAll("#hk-labels [data-key]")) {
        L[label.dataset.key] = label.textContent;
    }

    // ------------------------------------------------------------------ storage (IndexedDB)

    const dbReady = new Promise((resolve, reject) => {
        const open = indexedDB.open("tk_resort_hk", 1);
        open.onupgradeneeded = () => {
            open.result.createObjectStore("queue", { keyPath: "uid" });
            open.result.createObjectStore("cache");
        };
        open.onsuccess = () => resolve(open.result);
        open.onerror = () => reject(open.error);
    });

    async function store(name, mode, fn) {
        const db = await dbReady;
        return new Promise((resolve, reject) => {
            const tx = db.transaction(name, mode);
            const result = fn(tx.objectStore(name));
            tx.oncomplete = () => resolve(result && "result" in result ? result.result : undefined);
            tx.onerror = () => reject(tx.error);
        });
    }

    const queue = {
        add: (action) => store("queue", "readwrite", (s) => s.put(action)),
        all: async () => ((await store("queue", "readonly", (s) => s.getAll())) || []).sort((a, b) => a.seq - b.seq),
        remove: (uids) => store("queue", "readwrite", (s) => uids.forEach((uid) => s.delete(uid))),
    };
    const cache = {
        get: () => store("cache", "readonly", (s) => s.get("tasks")),
        set: (value) => store("cache", "readwrite", (s) => s.put(value, "tasks")),
    };

    // ------------------------------------------------------------------ server

    async function rpc(url, params) {
        const response = await fetch(url, {
            method: "POST",
            credentials: "same-origin",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ jsonrpc: "2.0", method: "call", params, id: Date.now() }),
        });
        if (response.redirected && response.url.includes("/web/login")) {
            window.location = "/web/login?redirect=/tk_resort/hk";
            throw new Error("login");
        }
        const data = await response.json();
        if (data.error) {
            throw new Error(data.error.data?.message || data.error.message);
        }
        return data.result;
    }

    // ------------------------------------------------------------------ state

    const state = { data: null, view: "list", taskId: null, filter: "mine", pending: 0, online: navigator.onLine,
                    busy: false, toast: null, layout: "list", enter: true, section: "tasks", roomId: null,
                    // "Report an Issue" / "Found an Item" being written: its kind, words and photo (kept across renders)
                    report: null, reportText: "", reportPhoto: null, reportSending: false, reportUnit: "",
                    // a found item being edited
                    itemId: null, itemText: "", itemStorage: "",
                    // the hotel shown, remembered on this phone
                    hotel: null, hotelMenu: false };
    try {
        state.hotel = Number(localStorage.getItem(HOTEL_KEY)) || null;
    } catch {
        // private browsing: the first hotel each time
    }
    if (!HOTELS.some((hotel) => hotel.id === state.hotel)) {
        state.hotel = HOTELS[0]?.id || null;
    }
    /** Only what is in the hotel shown (with one hotel, or none known, everything). */
    const here = (record) => HOTELS.length < 2 || record.property_id === state.hotel;
    let seq = Date.now();

    function task(id) {
        return state.data?.tasks.find((t) => t.id === id);
    }

    function toast(text) {
        state.toast = text;
        render();
        clearTimeout(toast.timer);
        toast.timer = setTimeout(() => { state.toast = null; render(); }, 2500);
    }

    async function load() {
        try {
            state.data = await rpc(API.tasks, {});
            state.online = true;
            await cache.set(state.data);
        } catch (error) {
            if (error.message === "login") {
                return;
            }
            state.online = false;
            state.data = state.data || (await cache.get()) || { tasks: [], user: root.dataset.user };
        }
        state.pending = (await queue.all()).length;
        render();
    }

    /** Record an action: shown at once, queued, sent when possible. */
    async function act(action) {
        const item = { ...action, uid: `${Date.now()}-${Math.random().toString(36).slice(2)}`, seq: seq++,
                       at: new Date().toISOString() };
        applyLocally(item);
        await queue.add(item);
        state.pending++;
        render();
        flush();
    }

    function applyLocally(action) {
        if (action.action === "mark_clean" || action.action === "mark_dirty") {
            const room = state.data?.rooms?.find((r) => r.id === action.unit_id);
            if (room) {
                room.hk_state = action.action === "mark_clean" ? "clean" : "dirty";
                room.hk_state_label = action.action === "mark_clean" ? L.clean : L.dirty;
                cache.set(state.data);
            }
            return;
        }
        if (action.action === "found_edit") {
            const item = state.data?.found?.find((i) => i.id === action.item_id);
            if (item) {
                Object.assign(item, { description: action.description, storage: action.storage });
                cache.set(state.data);
            }
            return;
        }
        const t = task(action.task_id);
        if (!t) {
            return;
        }
        const next = { start: "in_progress", done: "done", skip: "skipped", inspect: "inspected", reject: "todo" };
        if (action.action === "check") {
            const check = t.checks.find((c) => c.id === action.check_id);
            if (check) {
                check.done = action.done;
            }
        } else if (action.action === "note") {
            t.note = action.note;
        } else if (next[action.action] && !(action.action === "start" && t.state !== "todo")) {
            t.state = next[action.action];
        }
        if (state.data) {
            cache.set(state.data);
        }
    }

    let flushing = false;
    let flushAgain = false;   // an action recorded while sending: sent right after
    async function flush() {
        if (flushing) {
            flushAgain = true;
            return;
        }
        flushing = true;
        flushAgain = false;
        try {
            const actions = await queue.all();
            if (!actions.length) {
                return;
            }
            const result = await rpc(API.sync, { actions });
            await queue.remove(result.results.map((r) => r.uid));
            const refused = result.results.filter((r) => !r.ok);
            state.data = result;
            state.online = true;
            await cache.set(result);
            state.pending = (await queue.all()).length;
            toast(refused.length ? `${L.refused}: ${refused[0].error}` : L.sent);
        } catch {
            state.online = false;
            render();
            flushAgain = false;
        } finally {
            flushing = false;
        }
        if (flushAgain) {
            await flush();
        }
    }

    // ------------------------------------------------------------------ photos

    // a photo made smaller (1280 px at most): base64 JPEG, without the "data:" prefix
    function resize(file) {
        return new Promise((resolve) => {
            const img = new Image();
            img.onload = () => {
                const scale = Math.min(1, 1280 / Math.max(img.width, img.height));
                const canvas = document.createElement("canvas");
                canvas.width = Math.round(img.width * scale);
                canvas.height = Math.round(img.height * scale);
                canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
                resolve(canvas.toDataURL("image/jpeg", 0.8).split(",")[1]);
                URL.revokeObjectURL(img.src);
            };
            img.onerror = () => resolve(null);
            img.src = URL.createObjectURL(file);
        });
    }

    function pickPhoto() {
        return new Promise((resolve) => {
            const input = document.createElement("input");
            input.type = "file";
            input.accept = "image/*";
            input.capture = "environment";
            input.onchange = () => resolve(input.files[0] ? resize(input.files[0]) : null);
            input.click();
        });
    }

    // ------------------------------------------------------------------ rendering

    const h = (text) => String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

    // drawn in the page: the app has no icon font, and must open without a connection
    const ICONS = {
        back: '<path d="M15 5l-7 7 7 7"/>',
        book: '<path d="M5 5a2 2 0 0 1 2-2h12v15H7a2 2 0 0 0-2 2z"/><path d="M5 20a2 2 0 0 0 2 1h12"/>',
        camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"/><circle cx="12" cy="13" r="3.5"/>',
        alert: '<path d="M12 4l9 16H3z"/><path d="M12 10v5"/><path d="M12 18v.01"/>',
        search: '<circle cx="11" cy="11" r="6.5"/><path d="M20 20l-4.3-4.3"/>',
        list: '<path d="M4 6h16"/><path d="M4 12h16"/><path d="M4 18h16"/>',
        grid: '<path d="M4 4h7v7H4z"/><path d="M13 4h7v7h-7z"/><path d="M4 13h7v7H4z"/><path d="M13 13h7v7h-7z"/>',
        tasks: '<path d="M9 6h11"/><path d="M9 12h11"/><path d="M9 18h11"/><path d="M4 6l1 1 2-2"/><path d="M4 12l1 1 2-2"/><path d="M4 18l1 1 2-2"/>',
        tool: '<path d="M14 7a4 4 0 0 1 5-1l-3 3 2 2 3-3a4 4 0 0 1-5.3 5L8 21l-3-3 7-7.700a4 4 0 0 1 2-3.300z"/>',
        lock: '<path d="M6 11h12v9H6z"/><path d="M9 11V8a3 3 0 0 1 6 0v3"/>',
        logout: '<path d="M10 4H5v16h5"/><path d="M15 8l4 4-4 4"/><path d="M19 12H10"/>',
        plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
        down: '<path d="M6 9l6 6 6-6"/>',
        check: '<path d="M5 12l5 5 9-10"/>',
    };
    const icon = (name) => `<svg class="hk-icon" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name]}</svg>`;

    function visibleTasks() {
        const tasks = (state.data?.tasks || []).filter(here);
        if (state.filter === "inspect") {
            return tasks.filter((t) => t.state === "done");
        }
        if (state.filter === "mine") {
            return tasks.filter((t) => (t.mine || !t.assigned) && t.state !== "done");
        }
        return tasks;
    }

    /** How far the day is: the tasks of this person (all of them for a supervisor). */
    function summary() {
        const tasks = (state.data?.tasks || []).filter((t) => here(t) && (state.data?.supervisor || yours(t)));
        const count = (taskState) => tasks.filter((t) => t.state === taskState).length;
        const percent = tasks.length ? Math.round((count("done") * 100) / tasks.length) : 0;
        return `
            <div class="hk-summary">
                <div class="hk-ring" style="--hk-percent: ${percent}"><b>${percent}%</b></div>
                <div class="hk-counts">
                    <div class="hk-count"><b>${count("todo")}</b><span>${h(L.todo)}</span></div>
                    <div class="hk-count"><b>${count("in_progress")}</b><span>${h(L.in_progress)}</span></div>
                    <div class="hk-count"><b>${count("done")}</b><span>${h(L.cleaned)}</span></div>
                </div>
            </div>`;
    }

    function logo(hotel, name) {
        if (hotel?.logo) {
            return `<img class="hk-brand-logo" src="${h(hotel.logo)}" alt=""/>`;
        }
        const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((word) => word[0]).join("").toUpperCase();
        return `<span class="hk-brand-logo hk-brand-initials" aria-hidden="true">${h(initials)}</span>`;
    }

    /** The hotel: its logo and name; with several, a button that opens the list to switch. */
    function brand() {
        const hotel = HOTELS.find((x) => x.id === state.hotel);
        const name = hotel?.name || L.title;
        const many = HOTELS.length > 1;
        const inner = `${logo(hotel, name)}
            <span class="hk-hello"><b>${h(name)}</b>
                <small><span class="hk-dot ${state.online ? "hk-online" : "hk-offline"}"></span>${h(L.title)} · ${h(state.data?.user || root.dataset.user)}</small></span>
            ${many ? icon("down") : ""}`;
        return many ? `<button class="hk-brand" data-hotel-menu="1" aria-expanded="${state.hotelMenu}" aria-label="${h(L.choose_hotel)}: ${h(name)}">${inner}</button>`
                    : `<div class="hk-brand">${inner}</div>`;
    }

    function hotelMenu() {
        return state.hotelMenu ? `<div class="hk-hotels" role="menu" aria-label="${h(L.choose_hotel)}">${HOTELS.map((x) => `
            <button class="hk-hotel ${x.id === state.hotel ? "active" : ""}" role="menuitemradio" aria-checked="${x.id === state.hotel}" data-hotel="${x.id}">
                ${logo(x, x.name)}<span>${h(x.name)}</span>${x.id === state.hotel ? icon("check") : ""}</button>`).join("")}</div>` : "";
    }

    function header() {
        const tabs = [["mine", L.mine]];
        if (state.data?.all_tasks) {
            tabs.push(["all", L.all]);
        }
        if (state.data?.supervisor) {
            tabs.push(["inspect", L.inspect]);
        }
        const grid = state.layout === "grid";
        const tasksList = state.view === "list" && state.section === "tasks";
        const layout = tasksList ? `<button class="hk-layout" data-layout="${grid ? "list" : "grid"}" aria-label="${h(grid ? L.show_list : L.show_rooms)}">${icon(grid ? "list" : "grid")}</button>` : "";
        return `
            <header class="hk-header">
                <div class="hk-title">
                    ${brand()}
                    <span class="hk-title-end">
                        ${state.pending ? `<span class="hk-pending">${state.pending} ${h(L.pending)}</span>` : ""}
                        ${tabs.length > 1 ? "" : layout}
                        <a class="hk-logout" href="/web/session/logout?redirect=/web/login" data-logout="1" aria-label="${h(L.logout)}">${icon("logout")}</a>
                    </span>
                </div>
                ${hotelMenu()}
                ${tasksList ? `${summary()}${tabs.length > 1 ? `<nav class="hk-tabs">${tabs.map(([key, label]) =>
                    `<button class="hk-tab ${state.filter === key ? "active" : ""}" data-filter="${key}">${h(label)}</button>`).join("")}${layout}</nav>` : ""}` : ""}
                ${state.online ? "" : `<div class="hk-banner">${h(L.offline)}</div>`}
            </header>`;
    }

    /** Everything the app holds: at the foot of a phone or tablet, in the side panel of a desktop. */
    function nav() {
        const items = [["tasks", "tasks", L.tasks], ["rooms", "grid", L.rooms], ["found", "search", L.lost],
                       ["repairs", "tool", L.repairs], ["closed", "lock", L.closed]];
        return `<nav class="hk-nav">${items.map(([key, name, label]) => `
            <button class="hk-nav-item ${state.section === key ? "active" : ""}" data-section="${key}">${icon(name)}<span>${h(label)}</span></button>`).join("")}</nav>`;
    }

    /** A task is worked on by the person it is assigned to (or anyone, while it is free); a supervisor
     * still inspects the others' work. The server refuses the rest too. */
    const yours = (t) => t.mine || !t.assigned;

    /** What a swipe does on this card: right = good (cleaned, inspection passed), left = not now / again. */
    function swipeActions(t) {
        if (["todo", "in_progress"].includes(t.state) && yours(t)) {
            return { right: "done", left: "skip" };
        }
        if (t.state === "done" && state.data?.supervisor) {
            return { right: "inspect", left: "reject" };
        }
        return null;
    }

    function card(t) {
        const done = t.checks.filter((c) => c.done).length;
        const swipe = swipeActions(t);
        const label = { done: L.done, skip: L.skip, inspect: L.inspect_ok, reject: L.reject };
        return `
            <div class="hk-swipe" ${swipe ? `data-swipe="${t.id}"` : ""}>
            ${swipe ? `<span class="hk-swipe-right">✓ ${h(label[swipe.right])}</span>
                       <span class="hk-swipe-left">${h(label[swipe.left])}</span>` : ""}
            <button class="hk-card hk-${t.state}" data-task="${t.id}">
                <span class="hk-unit">${h(t.unit)}</span>
                <span class="hk-card-body">
                    <span class="hk-card-title">${h(t.kind_label)}</span>
                    <span class="hk-card-sub">${h(t.zone)}${t.assigned && !t.mine ? ` · ${h(t.assigned)}` : ""}</span>
                    ${t.checks.length ? `<span class="hk-meter"><i style="width: ${Math.round((done * 100) / t.checks.length)}%"></i></span>` : ""}
                </span>
                <span class="hk-card-side">
                    <span class="hk-chip hk-chip-${t.state}">${h(t.state_label)}</span>
                    ${t.priority === "1" ? `<span class="hk-flag hk-flag-arrival">${h(L.arrival)}</span>` : ""}
                    ${t.priority === "2" ? `<span class="hk-flag hk-flag-urgent">${h(L.urgent)}</span>` : ""}
                    ${t.checks.length ? `<span class="hk-progress">${done}/${t.checks.length}</span>` : ""}
                </span>
            </button>
            </div>`;
    }

    function listView() {
        const tasks = visibleTasks();
        const enter = state.enter ? "hk-enter" : "";
        if (!tasks.length) {
            return `<main class="hk-empty">${h(L.nothing)}</main>`;
        }
        if (state.layout === "grid") {
            return `<main class="hk-grid ${enter}">${tasks.map((t) => `
                <button class="hk-room hk-${t.state}" data-task="${t.id}"><b>${h(t.unit)}</b><small>${h(t.state_label)}</small></button>`).join("")}</main>`;
        }
        const hint = L.swipe_hint && tasks.some(swipeActions) ? `<p class="hk-hint">${h(L.swipe_hint)}</p>` : "";
        return `<main class="hk-list ${enter}">${hint}${tasks.map(card).join("")}</main>`;
    }

    const day = (text) => (text ? new Date(`${text}T00:00:00`).toLocaleDateString(document.documentElement.lang, { day: "numeric", month: "short" }) : "");

    const empty = () => `<p class="hk-nothing">${h(L.nothing_here)}</p>`;

    function roomsView() {
        const rooms = (state.data?.rooms || []).filter(here);
        return rooms.length ? `<main class="hk-grid ${state.enter ? "hk-enter" : ""}">${rooms.map((r) => `
            <button class="hk-room hk-r-${r.block_label ? "closed" : r.hk_state}" data-room="${r.id}"><b>${h(r.name)}</b><small>${h(r.block_label || r.hk_state_label)}</small></button>`).join("")}</main>`
            : `<main class="hk-empty">${h(L.nothing_here)}</main>`;
    }

    function roomView(room) {
        return `
            <main class="hk-detail ${state.enter ? "hk-enter" : ""}">
                <div class="hk-detail-main">
                    <button class="hk-back" data-back="1">${icon("back")} ${h(L.back)}</button>
                    <div class="hk-detail-head hk-r-${room.hk_state}">
                        <span class="hk-unit">${h(room.name)}</span>
                        <div><h1 class="hk-detail-unit">${h(room.hk_state_label)}</h1><div class="hk-detail-sub">${h(room.zone)}</div></div>
                    </div>
                    <dl class="hk-facts">
                        <div><dt>${h(L.today)}</dt><dd>${h(room.occupancy_label)}</dd></div>
                        ${room.block_label ? `<div><dt>${h(L.closed_now)}</dt><dd>${h(room.block_label)}</dd></div>` : ""}
                    </dl>
                </div>
                <aside class="hk-detail-side">
                    <div class="hk-actions hk-bar hk-bar-first">
                        ${room.hk_state === "dirty" ? `<button class="hk-btn hk-primary" data-mark="mark_clean">${h(L.mark_clean)}</button>` : ""}
                        ${room.hk_state === "dirty" ? "" : `<button class="hk-btn hk-ghost hk-wide" data-mark="mark_dirty">${h(L.mark_dirty)}</button>`}
                    </div>
                </aside>
            </main>`;
    }

    function foundView() {
        const items = (state.data?.found || []).filter(here);
        return `
            <main class="hk-list ${state.enter ? "hk-enter" : ""}">
                ${state.report ? `<div class="hk-full">${reportForm()}</div>` : `<button class="hk-btn hk-add" data-report="found">${icon("plus")} ${h(L.found)}</button>`}
                ${items.map((i) => `
                <button class="hk-card" data-item="${i.id}">
                    <span class="hk-card-body">
                        <span class="hk-card-title">${h(i.description)}</span>
                        <span class="hk-card-sub">${h(i.name)}${i.where ? ` · ${h(i.where)}` : ""} · ${day(i.date)}</span>
                        ${i.storage ? `<span class="hk-card-sub">${h(L.kept_in)}: ${h(i.storage)}</span>` : ""}
                    </span>
                    <span class="hk-card-side"><span class="hk-chip hk-chip-done">${h(i.state_label)}</span></span>
                </button>`).join("") || empty()}
            </main>`;
    }

    function itemView(item) {
        return `
            <main class="hk-detail ${state.enter ? "hk-enter" : ""}">
                <div class="hk-detail-main">
                    <button class="hk-back" data-back="1">${icon("back")} ${h(L.back)}</button>
                    <h1 class="hk-detail-unit">${h(item.name)}</h1>
                    <div class="hk-detail-sub">${h(item.where)} · ${day(item.date)}</div>
                    <section><h2>${h(L.describe)}</h2>
                    <input class="hk-note hk-item-text" aria-label="${h(L.describe)}" value="${h(state.itemText)}"/></section>
                    <section><h2>${h(L.kept_in)}</h2>
                    <input class="hk-note hk-item-storage" aria-label="${h(L.kept_in)}" value="${h(state.itemStorage)}"/></section>
                </div>
                <aside class="hk-detail-side">
                    <div class="hk-actions hk-bar-first"><button class="hk-btn hk-primary" data-save-item="1">${h(L.save)}</button></div>
                </aside>
            </main>`;
    }

    function repairsView() {
        const repairs = (state.data?.repairs || []).filter(here);
        return `
            <main class="hk-list ${state.enter ? "hk-enter" : ""}">
                ${state.report ? `<div class="hk-full">${reportForm()}</div>` : `<button class="hk-btn hk-add" data-report="issue">${icon("plus")} ${h(L.issue)}</button>`}
                ${repairs.map((r) => `
                <div class="hk-card">
                    <span class="hk-unit">${h(r.unit)}</span>
                    <span class="hk-card-body">
                        <span class="hk-card-title">${h(r.name)}</span>
                        <span class="hk-card-sub">${day(r.date)}</span>
                    </span>
                    <span class="hk-card-side"><span class="hk-chip hk-chip-in_progress">${h(r.stage)}</span></span>
                </div>`).join("") || empty()}
            </main>`;
    }

    function closedView() {
        const closed = (state.data?.closed || []).filter(here);
        return `
            <main class="hk-list ${state.enter ? "hk-enter" : ""}">
                ${closed.map((c) => `
                <div class="hk-card">
                    <span class="hk-unit">${h(c.unit)}</span>
                    <span class="hk-card-body">
                        <span class="hk-card-title">${h(c.reason)}</span>
                        <span class="hk-card-sub">${day(c.date_from)} → ${day(c.date_to)}</span>
                    </span>
                    <span class="hk-card-side"><span class="hk-chip">${h(c.kind_label)}</span></span>
                </div>`).join("") || empty()}
            </main>`;
    }

    function mainView() {
        if (state.view === "task") {
            return detailView(task(state.taskId));
        }
        if (state.view === "room") {
            return roomView(state.data.rooms.find((r) => r.id === state.roomId));
        }
        if (state.view === "item") {
            return itemView(state.data.found.find((i) => i.id === state.itemId));
        }
        return { rooms: roomsView, found: foundView, repairs: repairsView, closed: closedView, tasks: listView }[state.section]();
    }

    function detailView(t) {
        const buttons = [];
        const mine = yours(t);
        if (t.state === "todo" && mine) {
            buttons.push(`<button class="hk-btn hk-start" data-act="start">${h(L.start)}</button>`);
        }
        if ((t.state === "todo" || t.state === "in_progress") && mine) {
            buttons.push(`<button class="hk-btn hk-primary" data-act="done">${h(L.done)}</button>`);
            buttons.push(`<button class="hk-btn hk-ghost" data-act="skip">${h(L.skip)}</button>`);
        }
        if (t.state === "done" && state.data?.supervisor) {
            buttons.push(`<button class="hk-btn hk-primary" data-act="inspect">${h(L.inspect_ok)}</button>`);
            buttons.push(`<button class="hk-btn hk-ghost" data-act="reject">${h(L.reject)}</button>`);
        }
        const checked = t.checks.filter((c) => c.done).length;
        return `
            <main class="hk-detail ${state.enter ? "hk-enter" : ""}">
                <div class="hk-detail-main">
                <button class="hk-back" data-back="1">${icon("back")} ${h(L.back)}</button>
                <div class="hk-detail-head hk-${t.state}">
                    <span class="hk-unit">${h(t.unit)}</span>
                    <div>
                        <h1 class="hk-detail-unit">${h(t.kind_label)}</h1>
                        <div class="hk-detail-sub">${h(t.zone)} · <span class="hk-chip hk-chip-${t.state}">${h(t.state_label)}</span></div>
                    </div>
                </div>
                ${mine ? "" : `<div class="hk-banner">${h(L.assigned)} ${h(t.assigned)}. ${h(L.not_yours)}</div>`}
                ${t.guest_note ? `<div class="hk-guest-note"><b>${h(L.guest_note)}:</b> ${h(t.guest_note)}</div>` : ""}
                ${t.guide_url ? `<a class="hk-guide" href="${h(t.guide_url)}" target="_blank" rel="noopener">${icon("book")} ${h(L.guide)}</a>` : ""}
                ${t.checks.length ? `<section><h2><span>${h(L.checklist)}</span><span>${checked}/${t.checks.length}</span></h2>
                    <span class="hk-meter"><i style="width: ${Math.round((checked * 100) / t.checks.length)}%"></i></span>
                    <ul class="hk-checks">${t.checks.map((c) => `
                    <li><label><input type="checkbox" data-check="${c.id}" ${c.done ? "checked" : ""} ${mine ? "" : "disabled"}/> <span>${h(c.name)}</span></label></li>`).join("")}</ul></section>` : ""}
                </div>
                <aside class="hk-detail-side">
                <section><h2>${h(L.note)}</h2>
                <textarea class="hk-note" rows="2" aria-label="${h(L.note)}" ${mine ? "" : "readonly"}>${h(t.note)}</textarea></section>
                ${buttons.length ? `<div class="hk-actions hk-bar">${buttons.join("")}</div>` : ""}
                ${state.report ? reportForm() : `<div class="hk-actions hk-secondary">
                    ${mine ? `<button class="hk-btn hk-ghost" data-act="photo">${icon("camera")} ${h(L.photo)}</button>` : ""}
                    <button class="hk-btn hk-ghost" data-report="issue">${icon("alert")} ${h(L.issue)}</button>
                    <button class="hk-btn hk-ghost" data-report="found">${icon("search")} ${h(L.found)}</button>
                </div>`}
                </aside>
            </main>`;
    }

    // written in the page (no browser pop-ups: a phone may block the camera after one, and nothing is sent)
    function reportForm() {
        const title = state.report === "found" ? h(L.found) : h(L.issue);
        const rooms = state.view === "task" ? "" : `
                <select class="hk-note hk-room-select" aria-label="${h(L.choose_room)}">
                    <option value="">${h(L.choose_room)}</option>
                    ${(state.data?.rooms || []).filter(here).map((r) => `<option value="${r.id}" ${String(r.id) === state.reportUnit ? "selected" : ""}>${h(r.name)}</option>`).join("")}
                </select>`;
        return `
            <section class="hk-report">
                <h2>${title}</h2>
                ${rooms}
                <textarea class="hk-report-text" rows="3" aria-label="${h(L.describe)}"
                          placeholder="${h(L.describe)}">${h(state.reportText)}</textarea>
                <div class="hk-actions">
                    <label class="hk-btn hk-ghost hk-file">${icon("camera")} ${h(L.photo)}${state.reportPhoto ? " ✓" : ""}
                        <input type="file" accept="image/*" capture="environment" class="hk-report-photo" hidden="hidden"/></label>
                    <button class="hk-btn hk-ghost" data-report-cancel="1">${h(L.cancel)}</button>
                    <button class="hk-btn hk-primary" data-report-send="1" ${state.reportSending ? "disabled" : ""}>${h(L.send)}</button>
                </div>
            </section>`;
    }

    function closeReport() {
        Object.assign(state, { report: null, reportText: "", reportPhoto: null, reportSending: false, reportUnit: "" });
    }

    function render() {
        const gone = { task: () => !task(state.taskId), room: () => !state.data?.rooms?.some((r) => r.id === state.roomId),
                       item: () => !state.data?.found?.some((i) => i.id === state.itemId) }[state.view];
        if (gone?.()) {
            state.view = "list";
        }
        const typing = ["hk-report-text", "hk-item-text", "hk-item-storage"].find(
            (name) => document.activeElement?.classList.contains(name));
        root.innerHTML = `<div class="hk-side ${state.view === "list" ? "" : "hk-side-open"}">${header()}${nav()}</div>` + mainView()
            + (state.toast ? `<div class="hk-toast">${h(state.toast)}</div>` : "");
        state.enter = false;
        document.title = `${HOTELS.find((x) => x.id === state.hotel)?.name || ""}${HOTELS.length ? " · " : ""}${L.title}`;
        if (typing) {
            const text = root.querySelector(`.${typing}`);
            text?.focus();
            text?.setSelectionRange(text.value.length, text.value.length);
        }
        window.tkHkReady = true;
    }

    // ------------------------------------------------------------------ events

    // swipe a card: past SWIPE_PX the action is armed; released, it is done. Vertical moves scroll the list.
    const SWIPE_PX = 90;
    let swipe = null;
    let swallowClickUntil = 0;

    function resetSwipe(s) {
        s.card.style.transform = "";
        s.row.classList.remove("hk-swiping-right", "hk-swiping-left", "hk-swipe-armed");
    }

    root.addEventListener("pointerdown", (ev) => {
        const row = ev.target.closest("[data-swipe]");
        if (row && ev.button === 0) {
            swipe = { row, card: row.querySelector(".hk-card"), id: Number(row.dataset.swipe), x: ev.clientX,
                      y: ev.clientY, dx: 0, active: false };
        }
    });
    root.addEventListener("pointermove", (ev) => {
        if (!swipe) {
            return;
        }
        const dx = ev.clientX - swipe.x;
        const dy = ev.clientY - swipe.y;
        if (!swipe.active) {
            if (Math.abs(dy) > 12 && Math.abs(dy) > Math.abs(dx)) {
                swipe = null;   // scrolling
                return;
            }
            if (Math.abs(dx) < 12) {
                return;
            }
            swipe.active = true;
            try {
                swipe.row.setPointerCapture(ev.pointerId);
            } catch {
                // synthetic events (tests) have no pointer to capture
            }
        }
        swipe.dx = dx;
        swipe.card.style.transform = `translateX(${dx}px)`;
        swipe.row.classList.toggle("hk-swiping-right", dx > 0);
        swipe.row.classList.toggle("hk-swiping-left", dx < 0);
        swipe.row.classList.toggle("hk-swipe-armed", Math.abs(dx) >= SWIPE_PX);
    });
    async function endSwipe() {
        const s = swipe;
        swipe = null;
        if (!s || !s.active) {
            return;
        }
        swallowClickUntil = Date.now() + 400;   // the click after a swipe does not open the task
        const t = task(s.id);
        const actions = t && swipeActions(t);
        if (actions && Math.abs(s.dx) >= SWIPE_PX) {
            if (navigator.vibrate) {
                navigator.vibrate(15);
            }
            await act({ task_id: s.id, action: s.dx > 0 ? actions.right : actions.left });
        } else {
            resetSwipe(s);
        }
    }
    root.addEventListener("pointerup", endSwipe);
    root.addEventListener("pointercancel", () => {
        if (swipe?.active) {
            resetSwipe(swipe);
        }
        swipe = null;
    });

    root.addEventListener("click", async (ev) => {
        const el = ev.target.closest(
            "[data-hotel-menu],[data-hotel],[data-logout],[data-filter],[data-layout],[data-section],[data-room],[data-item],[data-mark],[data-save-item],[data-task],[data-back],[data-act],[data-report],[data-report-cancel],[data-report-send]");
        if (state.hotelMenu && !el?.dataset.hotelMenu && !el?.dataset.hotel) {
            state.hotelMenu = false;   // a click anywhere else closes the list of hotels
            render();
        }
        if (!el || Date.now() < swallowClickUntil) {
            return;
        }
        if (el.dataset.hotelMenu) {
            state.hotelMenu = !state.hotelMenu;
            render();
            root.querySelector(state.hotelMenu ? ".hk-hotel.active" : ".hk-brand")?.focus();
        } else if (el.dataset.hotel) {
            Object.assign(state, { hotel: Number(el.dataset.hotel), hotelMenu: false, view: "list", enter: true });
            closeReport();
            try {
                localStorage.setItem(HOTEL_KEY, String(state.hotel));
            } catch {
                // not remembered: the first hotel next time
            }
            render();
            root.querySelector(".hk-brand")?.focus();
            window.scrollTo(0, 0);
        } else if (el.dataset.logout) {
            // a phone can be shared: the next person must not find this person's day (guest notes) on it
            ev.preventDefault();
            await store("cache", "readwrite", (s) => s.clear());
            window.location = el.href;
        } else if (el.dataset.filter) {
            state.filter = el.dataset.filter;
            state.enter = true;
            render();
        } else if (el.dataset.layout) {
            state.layout = el.dataset.layout;
            state.enter = true;
            render();
        } else if (el.dataset.section) {
            Object.assign(state, { section: el.dataset.section, view: "list", enter: true });
            closeReport();
            render();
            window.scrollTo(0, 0);
        } else if (el.dataset.room) {
            Object.assign(state, { view: "room", roomId: Number(el.dataset.room), enter: true });
            render();
            window.scrollTo(0, 0);
        } else if (el.dataset.item) {
            const item = state.data.found.find((i) => i.id === Number(el.dataset.item));
            Object.assign(state, { view: "item", itemId: item.id, itemText: item.description, itemStorage: item.storage, enter: true });
            render();
            window.scrollTo(0, 0);
        } else if (el.dataset.mark) {
            await act({ action: el.dataset.mark, unit_id: state.roomId });
            Object.assign(state, { view: "list", enter: true });
            render();
        } else if (el.dataset.saveItem) {
            await act({ action: "found_edit", item_id: state.itemId, description: state.itemText, storage: state.itemStorage });
            Object.assign(state, { view: "list", enter: true });
            render();
        } else if (el.dataset.task) {
            state.view = "task";
            state.taskId = Number(el.dataset.task);
            state.enter = true;
            closeReport();
            render();
            window.scrollTo(0, 0);
        } else if (el.dataset.back) {
            state.view = "list";
            state.enter = true;
            closeReport();
            render();
        } else if (el.dataset.act === "photo") {
            const photo = await pickPhoto();
            if (photo) {
                await act({ task_id: state.taskId, action: "photo", photo });
            }
        } else if (el.dataset.act) {
            const action = el.dataset.act;
            await act({ task_id: state.taskId, action });
            if (["done", "skip", "inspect", "reject"].includes(action)) {
                state.view = "list";
                render();
            }
        } else if (el.dataset.report) {
            closeReport();
            state.report = el.dataset.report;
            render();
            root.querySelector(".hk-report-text")?.focus();
        } else if (el.dataset.reportCancel) {
            closeReport();
            render();
        } else if (el.dataset.reportSend) {
            const description = state.reportText.trim();
            const fromTask = state.view === "task";
            if (!description || (!fromTask && !state.reportUnit)) {
                root.querySelector(!description ? ".hk-report-text" : ".hk-room-select")?.focus();
                return;
            }
            state.reportSending = true;
            render();
            try {
                await rpc(API.report, { task_id: fromTask ? state.taskId : null, unit_id: fromTask ? null : Number(state.reportUnit),
                                        kind: state.report, description, photo: state.reportPhoto });
                closeReport();
                toast(L.sent);
                load();
            } catch (error) {
                state.reportSending = false;
                toast(`${L.refused}: ${error.message}`);
            }
        }
    });

    root.addEventListener("input", (ev) => {
        if (ev.target.classList.contains("hk-report-text")) {
            state.reportText = ev.target.value;
        } else if (ev.target.classList.contains("hk-item-text")) {
            state.itemText = ev.target.value;
        } else if (ev.target.classList.contains("hk-item-storage")) {
            state.itemStorage = ev.target.value;
        }
    });

    root.addEventListener("change", async (ev) => {
        if (ev.target.classList.contains("hk-room-select")) {
            state.reportUnit = ev.target.value;
        } else if (ev.target.classList.contains("hk-report-photo")) {
            const file = ev.target.files[0];
            state.reportPhoto = file ? await resize(file) : null;
            render();
        } else if (ev.target.dataset.check) {
            act({ task_id: state.taskId, action: "check", check_id: Number(ev.target.dataset.check),
                  done: ev.target.checked });
        } else if (ev.target.classList.contains("hk-note")) {
            act({ task_id: state.taskId, action: "note", note: ev.target.value });
        }
    });

    root.addEventListener("keydown", (ev) => {
        if (ev.key === "Escape" && state.hotelMenu) {
            state.hotelMenu = false;
            render();
            root.querySelector(".hk-brand")?.focus();
        }
    });

    window.addEventListener("online", () => { state.online = true; flush().then(load); });
    window.addEventListener("offline", () => { state.online = false; render(); });
    setInterval(() => { if (navigator.onLine && !flushing) { flush().then(load); } }, 30000);

    if ("serviceWorker" in navigator) {
        navigator.serviceWorker.register("/tk_resort/hk/sw.js", { scope: "/tk_resort/hk" }).catch(() => {});
    }
    flush().finally(load);
})();
