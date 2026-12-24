# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Clean daily demand of one product in one warehouse. Plain Python, no Odoo: the model feeds it dicts.

What it fixes in the history before anything is guessed from it:
- a day that ended with an empty shelf is not "nobody wanted it": its sales are filled with the usual rate around it;
- one huge day (a project order) is cut to the usual day, unless the planner said to keep it;
- customer returns are taken off;
- days before the product was ever in stock or sold do not count (new products).
"""
from bisect import bisect_left, bisect_right
from datetime import timedelta
from statistics import median, pstdev

FILL_WINDOW = 14         # days each side of an empty-shelf day used to guess its sales
FILL_WINDOW_WIDE = 45    # used when the short window has too few days with stock
FILL_MIN_DAYS = 7        # days with stock needed in a window to trust its rate
SPIKE_WINDOW = 21        # a day is compared with the selling days this close to it, so a season is not "one-off"
SPIKE_MIN_NEIGHBOURS = 5
EPS = 1e-6


def month_start(day):
    return day.replace(day=1)


def analyse(start, end, out, returned, delta, on_hand, kept_days=(), spike_factor=5.0, spike_min_days=10,
            pending=None, spread_days=1, held=None):
    """Clean the history of one product in one warehouse.

    start, end: first and last day (dates, both included); end is normally yesterday or today.
    out: {date: qty that left to customers or production}; returned: {date: qty customers sent back};
    delta: {date: net change of the stock in this warehouse}; on_hand: stock now (= at the end of `end`).
    kept_days: days the planner said are real demand, never cut.
    pending: {date: qty} of confirmed customer orders that stock could not cover. It is real demand (it raises the
    real demand) but it was not sold, so it is not in the plain average.
    held: {date: qty} of confirmed customer orders the stock already holds for them: counted as sold.
    Waiting orders (pending and held) count from the first one; `spread_days` keeps a single order of a new product
    from becoming every day's demand.
    spread_days: a product that has been on sale for fewer days than this has its sales spread over this many days,
    so the first day's sales are not taken as every day's sales.
    Returns {'months': [...], 'spikes': [...], 'totals': {...}}.
    """
    days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    count = len(days)
    pending, held = pending or {}, held or {}
    waiting_days = set(pending) | set(held)

    # stock at the end of each day, walking back from today
    stock_end = [0.0] * count
    level = on_hand
    for i in range(count - 1, -1, -1):
        stock_end[i] = level
        level -= delta.get(days[i], 0.0)
    # stock set by hand or imported without moves: the walk back dips below zero. That stock was already there
    # before the first recorded move, so lift the whole line until its lowest point is zero.
    lowest = min(stock_end, default=0.0)
    if lowest < -EPS:
        stock_end = [level - lowest for level in stock_end]

    # life starts on the first day the product had stock, was sold or was ordered by a customer
    life = next((i for i in range(count)
                 if stock_end[i] > EPS or out.get(days[i], 0.0) > EPS or days[i] in waiting_days), count)
    sold = [out.get(day, 0.0) + held.get(day, 0.0) for day in days]
    # what customers asked for each day: what was sold plus confirmed orders still waiting for stock
    asked = [sold[i] + pending.get(days[i], 0.0) for i in range(count)]
    empty = [i >= life and stock_end[i] <= EPS for i in range(count)]

    # one-off huge days: only judged when there are enough selling days to know the usual day, and against the
    # selling days around it (only days already far above the whole-period usual day are looked at closely).
    # A big order still waiting for stock is judged too: it is not more "usual" because the shelf was short.
    selling_days = [i for i in range(life, count) if asked[i] > EPS]
    kept = set(kept_days)
    spikes, want = [], list(asked)
    if len(selling_days) >= spike_min_days:
        overall = median(asked[i] for i in selling_days)
        for i in selling_days:
            if asked[i] <= spike_factor * overall:
                continue
            low, high = bisect_left(selling_days, i - SPIKE_WINDOW), bisect_right(selling_days, i + SPIKE_WINDOW)
            near = [asked[j] for j in selling_days[low:high] if j != i]
            usual = median(near) if len(near) >= SPIKE_MIN_NEIGHBOURS else overall
            if asked[i] > spike_factor * usual:
                is_kept = days[i] in kept
                spikes.append({'date': days[i], 'sold': asked[i], 'usual': usual, 'kept': is_kept})
                if not is_kept:
                    want[i] = usual

    # usual rate around an empty-shelf day, from days that had stock (prefix sums keep it fast)
    qty_sum, day_sum = [0.0] * (count + 1), [0] * (count + 1)
    for i in range(count):
        in_stock = i >= life and not empty[i]
        qty_sum[i + 1] = qty_sum[i] + (want[i] if in_stock else 0.0)
        day_sum[i + 1] = day_sum[i] + (1 if in_stock else 0)

    def rate_around(i):
        for width in (FILL_WINDOW, FILL_WINDOW_WIDE):
            low, high = max(life, i - width), min(count, i + width + 1)
            known = day_sum[high] - day_sum[low]
            if known >= FILL_MIN_DAYS:
                return (qty_sum[high] - qty_sum[low]) / known
        return 0.0

    clean = [max(want[i], rate_around(i)) if empty[i] else want[i] for i in range(count)]

    # day-to-day ups and downs over the last year, around each month's own average (the season is not noise)
    month_of = [month_start(day) for day in days]     # once per day: the nightly run analyses thousands of lines
    recent = range(max(life, count - 365), count)
    month_avg = {}
    for i in recent:
        total, n = month_avg.get(month_of[i], (0.0, 0))
        month_avg[month_of[i]] = (total + clean[i], n + 1)
    noise = [clean[i] - month_avg[month_of[i]][0] / month_avg[month_of[i]][1] for i in recent]
    last_sale = next((days[i] for i in range(count - 1, life - 1, -1) if sold[i] > EPS), False)

    months = {}
    for i in range(life, count):
        row = months.setdefault(month_of[i], {
            'month': month_of[i], 'days': 0, 'stockout_days': 0,
            'sold': 0.0, 'returned': 0.0, 'spike_cut': 0.0, 'clean': 0.0})
        row['days'] += 1
        row['stockout_days'] += empty[i]
        row['sold'] += sold[i]
        row['returned'] += returned.get(days[i], 0.0)
        row['spike_cut'] += asked[i] - want[i]
        row['clean'] += clean[i]
    for row in months.values():
        row['clean'] = max(0.0, row['clean'] - row['returned'])

    rows = sorted(months.values(), key=lambda r: r['month'])
    life_days = sum(r['days'] for r in rows)
    totals = {
        'days': life_days,
        'first_day': days[life] if life < count else False,
        'sold': sum(r['sold'] for r in rows),
        'returned': sum(r['returned'] for r in rows),
        'spike_cut': sum(r['spike_cut'] for r in rows),
        'stockout_days': sum(r['stockout_days'] for r in rows),
        'clean': sum(r['clean'] for r in rows),
        'daily_noise': pstdev(noise) if len(noise) > 1 else 0.0,
        'last_sale': last_sale,
    }
    rate_days = max(life_days, spread_days) if life_days else 0
    totals['plain_daily'] = max(0.0, totals['sold'] - totals['returned']) / rate_days if rate_days else 0.0
    totals['clean_daily'] = totals['clean'] / rate_days if rate_days else 0.0
    return {'months': rows, 'spikes': spikes, 'totals': totals}