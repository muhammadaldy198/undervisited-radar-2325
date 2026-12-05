#!/usr/bin/env python3
"""Rank undervisited games likeliest to break out from a JSON snapshot."""

import glob
import json
import math
import os
import statistics
import sys

MU = [8.06783, 0.524672, 1.389871, 3.572775, 0.022366, 0.095484, 4.763885,
      4.779516, 0.154909, 0.148434, 0.120543, 0.115469, 0.045355, 0.22175,
      1.039338, -0.501033, 0.039215, 3.333556, -1.839567, -2.337977, 0.378148]
COEF = [-0.031867, 0.038975, -0.031403, 0.053532, 0.377414, -0.009422,
        0.126766, 0.245998, 0.181023, 0.124376, -0.058108, -0.233934,
        0.129945, -0.766381, -0.014392, 0.063436, 0.046547, 0.234224,
        0.038051, 0.146001, -0.032139]
BASE = -1.695945
# Ridge-margin model fitted on public practice snapshots.


def clamp(value, low, high):
    return max(low, min(high, value))


def mean(values):
    return sum(values) / len(values) if values else 0.0


def platform_drift(games):
    drifts = []
    for game in games:
        daily = game.get("daily_visits") or []
        half = len(daily) // 2
        if half == 0:
            continue
        first = sum(daily[:half])
        second = sum(daily[half:2 * half])
        if first > 200 and second > 0:
            drifts.append(math.log(second / first))
    return statistics.median(drifts) if drifts else 0.0


def pick_cap(drift):
    if drift < -0.08:
        return 0
    if drift < 0:
        return 2
    if drift < 0.08:
        return 5
    return 10


def fit(daily, lo, hi):
    """Least-squares fit of log(daily[i] + 3) against index i in [lo, hi]."""
    points = [(i, math.log(daily[i] + 3)) for i in range(lo, hi + 1)]
    if len(points) <= 1:
        intercept = points[0][1] if points else 0.0
        return 0.0, intercept, points
    x_mean = mean([p[0] for p in points])
    y_mean = mean([p[1] for p in points])
    denom = sum((x - x_mean) ** 2 for x, _ in points)
    slope = (sum((x - x_mean) * (y - y_mean) for x, y in points) / denom
             if denom else 0.0)
    return slope, y_mean - slope * x_mean, points


def score_game(game, drift):
    visits = game.get("visits", 0)
    favorites = game.get("favorites", 0)
    session = game.get("avg_session_min", 0)
    age = game.get("days_since_release", 0)
    daily = game.get("daily_visits") or []
    n = len(daily)
    age_int = int(age)
    start = max(0, n - age_int)

    fav = favorites / max(1, visits)
    last3 = mean(daily[-3:]) if daily else 0.0
    last1 = daily[-1] if daily else 0.0
    peak = max(daily) if daily else 0.0

    if n:
        slope_all, intercept, points = fit(daily, start, n - 1)
        slope7, _, _ = fit(daily, max(start, n - 7), n - 1)
        slope_recent, _, _ = fit(daily, max(start, n - 5), n - 1)
    else:
        slope_all = slope7 = slope_recent = 0.0
        intercept, points = 0.0, []

    if age >= 6 and n >= 6:
        prior3 = mean(daily[-6:-3])
    elif age > 3:
        prior3 = mean(daily[start:-3]) if daily[start:-3] else last3
    else:
        prior3 = last3

    if len(points) <= 2:
        volatility = 0.3
    else:
        residuals = [y - (intercept + slope_all * x) for x, y in points]
        volatility = statistics.pstdev(residuals)

    median_last7 = statistics.median(daily[-7:]) if daily else 0.0
    quality = (fav - 0.05) * 20 + (session - 14) / 10

    capped_slope7 = clamp(slope7, -0.05, 0.25)
    projected = visits + last3 * sum(
        math.exp(capped_slope7 * t) for t in range(1, 31))

    capped_slope_all = clamp(slope_all, -0.05, 0.25)
    tau = clamp(10 + 8 * quality, 3, 40)
    projected_decay = visits + last3 * sum(
        math.exp(capped_slope_all * tau * (1 - math.exp(-t / tau)))
        for t in range(1, 31))

    features = [
        math.log(visits + 10),
        fav * 10,
        session / 10,
        math.log(max(1, age)),
        1 if age == 1 else 0,
        1 if age <= 3 else 0,
        math.log(last3 + 3),
        math.log(last1 + 3),
        slope_all * 10,
        slope7 * 10,
        slope_recent * 10,
        (slope7 - drift / 7) * 10,
        math.log((last3 + 3) / (prior3 + 3)),
        volatility,
        math.log((peak + 3) / (median_last7 + 3)),
        math.log((last1 + 3) / (peak + 3)),
        quality,
        math.log(max(1, 100000 - visits) / (last3 * 30 + 30)),
        math.log(max(projected, 1e-9) / 100000),
        math.log(max(projected_decay, 1e-9) / 100000),
        quality ** 2 / 4,
    ]
    return BASE + sum(c * (f - m) for c, f, m in zip(COEF, features, MU))


def rank(data):
    games = data.get("games", []) if isinstance(data, dict) else []
    drift = platform_drift(games)
    cap = pick_cap(drift)
    eligible = [g for g in games if g.get("visits", 0) < 25000]
    scored = [(score_game(g, drift), g.get("id")) for g in eligible]
    scored.sort(key=lambda item: (-item[0], str(item[1])))
    return [game_id for _, game_id in scored[:cap]]


def process(input_path, output_path):
    with open(input_path, encoding="utf-8") as handle:
        data = json.load(handle)
    result = {"ranked": rank(data)}
    if output_path:
        directory = os.path.dirname(os.path.abspath(output_path))
        os.makedirs(directory, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(result, handle)
            handle.write("\n")
    else:
        json.dump(result, sys.stdout)
        sys.stdout.write("\n")


def main(argv):
    if len(argv) > 1:
        process(argv[1], argv[2] if len(argv) > 2 else None)
        return 0
    input_path = os.environ.get("MAKEFUN_INPUT") or os.environ.get("INPUT")
    output_path = os.environ.get("MAKEFUN_OUTPUT") or os.environ.get("OUTPUT")
    if input_path or output_path:
        process(input_path, output_path)
        return 0
    os.makedirs("/output", exist_ok=True)
    for input_path in sorted(glob.glob("/input/*.in")):
        stem = os.path.splitext(os.path.basename(input_path))[0]
        process(input_path, os.path.join("/output", stem + ".out"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
