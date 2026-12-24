# -*- coding: utf-8 -*-
# Copyright 2020-Today TechKhedut.
# Part of TechKhedut. See LICENSE file for full copyright and licensing details.
"""Guess the coming months from the cleaned monthly demand. Plain Python, no Odoo.

Five ways to guess. Each is tried on the past: hide the last 3 months, guess them from the months before, compare
with what really happened. The way that was closest is used for the coming months (a simpler way wins a near tie).
Then the order levels: demand while the vendor delivers + a buffer for the days that sell more than usual.
"""
from datetime import timedelta
from math import ceil, sqrt
from statistics import NormalDist, mean, pstdev

from dateutil.relativedelta import relativedelta

METHODS = ['steady', 'recent', 'trend', 'seasonal', 'slow']   # simplest first: it wins a near tie
TEST_MONTHS = 3
MIN_MONTHS = 6            # fewer months to learn from than this: too new to test, plain average
SEASON_MONTHS = 13        # a season needs to have come back once
NEAR_TIE = 0.02
ALPHA, BETA, DAMP = 0.4, 0.2, 0.9


def _level_smooth(values, alpha=ALPHA):
    level = values[0]
    for value in values[1:]:
        level = alpha * value + (1 - alpha) * level
    return level


def forecast(method, values, months, horizon):
    """`horizon` monthly guesses after the last month of `values` (`months` are their first days)."""
    if not values:
        return [0.0] * horizon
    if method == 'steady':
        return [mean(values[-12:])] * horizon
    if method == 'recent':
        return [_level_smooth(values)] * horizon
    if method == 'trend':
        level, trend = values[0], (values[1] - values[0]) if len(values) > 1 else 0.0
        for value in values[1:]:
            last = level
            level = ALPHA * value + (1 - ALPHA) * (level + DAMP * trend)
            trend = BETA * (level - last) + (1 - BETA) * DAMP * trend
        out, step = [], 0.0
        for h in range(1, horizon + 1):
            step += DAMP ** h
            out.append(max(0.0, level + step * trend))
        return out
    if method == 'seasonal':
        overall = mean(values[-24:])
        by_month = {}
        for value, month in zip(values[-24:], months[-24:]):
            by_month.setdefault(month.month, []).append(value)
        index = {m: (mean(v) / overall if overall else 1.0) for m, v in by_month.items()}
        recent = [v / index[m.month] for v, m in zip(values[-3:], months[-3:]) if index.get(m.month)]
        level = mean(recent) if recent else overall
        return [max(0.0, level * index.get((months[-1] + relativedelta(months=h)).month, 1.0))
                for h in range(1, horizon + 1)]
    if method == 'slow':
        # Croston with the usual 5 % correction: how much when it sells, and how many months between sales
        sizes, gaps, gap = [], [], 1
        for value in values:
            if value > 0:
                sizes.append(value)
                gaps.append(gap)
                gap = 1
            else:
                gap += 1
        if len(sizes) < 2:
            return [mean(values)] * horizon
        return [0.95 * _level_smooth(sizes, 0.2) / _level_smooth(gaps, 0.2)] * horizon
    raise ValueError(method)


def miss(actual, guess):
    """How far the guess was from the real demand (0 = perfect): half month by month, half on the total, because a
    rare seller can never hit each month but must hit the total. Nothing sold and nothing guessed = perfect."""
    total = sum(actual)
    if not total:
        return 0.0 if not sum(guess) else 1.0
    by_month = sum(abs(a - g) for a, g in zip(actual, guess)) / total
    on_total = abs(total - sum(guess)) / total
    return (by_month + on_total) / 2


def choose(values, months, horizon=6):
    """{'method', 'accuracy' (0-1 or None), 'tested': {method: accuracy}, 'months': [(first day, qty), ...]}."""
    if len(values) < MIN_MONTHS + TEST_MONTHS:
        method, accuracy, tested = 'new', None, {}
    else:
        train, test = values[:-TEST_MONTHS], values[-TEST_MONTHS:]
        tested = {}
        for name in METHODS:
            if name == 'seasonal' and len(train) < SEASON_MONTHS:
                continue
            if name == 'slow' and sum(1 for v in train if v <= 0) < len(train) / 4:
                continue     # a slow seller has months without any sale
            tested[name] = max(0.0, 1 - miss(test, forecast(name, train, months[:-TEST_MONTHS], TEST_MONTHS)))
        best = max(tested.values())
        method = next(name for name in METHODS if name in tested and tested[name] >= best - NEAR_TIE)
        accuracy = tested[method]
    guess = forecast('steady' if method == 'new' else method, values, months, horizon) if values else [0.0] * horizon
    start = months[-1] if months else None
    future = [(start + relativedelta(months=h + 1), qty) for h, qty in enumerate(guess)] if start else []
    return {'method': method, 'accuracy': accuracy, 'tested': tested, 'months': future}


def steadiness(values):
    """How much the months jump around: spread divided by the average (0 = every month the same)."""
    last = values[-12:]
    avg = mean(last) if last else 0.0
    return pstdev(last) / avg if avg else None


def per_day(future, today):
    """Function giving the guessed sales of one day `offset` days after today."""
    rates = {month: qty / ((month + relativedelta(months=1)) - month).days for month, qty in future}
    fallback = future[-1][1] / 30 if future else 0.0

    def rate(offset):
        day = today + timedelta(days=offset)
        return rates.get(day.replace(day=1), fallback)
    return rate


def demand_between(rate, first, last):
    """Guessed sales from day `first` to day `last` (not included), days counted from today."""
    return sum(rate(day) for day in range(int(first), int(ceil(last))))


def days_left(rate, stock, cap=365):
    """Days the stock lasts at the guessed sales."""
    if stock <= 0:
        return 0
    used = 0.0
    for day in range(cap):
        used += rate(day)
        if used > stock:
            return day
    return cap


def levels(rate, lead_days, cover_days, daily_noise, service_level, lead_std=0.0):
    """(order point, fill-up level, buffer), in whole units. The buffer covers `service_level` % of days: the usual
    daily ups and downs over the delivery time, and deliveries that come later than usual."""
    z = NormalDist().inv_cdf(min(max(service_level, 50.0), 99.9) / 100)
    lead = max(lead_days, 1)
    during = demand_between(rate, 0, lead)
    per_day = during / lead
    buffer = z * sqrt(lead * daily_noise ** 2 + (per_day * lead_std) ** 2)
    low = during + buffer
    high = low + demand_between(rate, lead_days, lead_days + cover_days)
    return float(ceil(low)), float(ceil(high)), buffer
