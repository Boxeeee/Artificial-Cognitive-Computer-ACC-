# Copyright (c) 2026 BOX
# ORCID: https://orcid.org/0009-0004-8118-3626
# SPDX-License-Identifier: Apache-2.0

"""ACC evidence study: does spreading activation between neighbours help fault detection?

Every method is tuned on seeds 1000-1009 and scored on unseen seeds 3000-3099.
Synthetic data only. Cluster growing is a known technique, not a new invention.
Run: python -m experiments.evidence_study
"""
import random
import statistics as st

SHAPES = ("square", "line", "L", "random")
GRAPHS = ("grid", "sparse")
TUNE, TEST = range(1000, 1010), range(3000, 3100)


def make_graph(kind, seed, side=10):
    n = side * side
    nb = [set() for _ in range(n)]
    def link(a, b):
        nb[a].add(b); nb[b].add(a)
    if kind == "grid":
        for i in range(n):
            if i % side < side - 1: link(i, i + 1)
            if i + side < n: link(i, i + side)
    else:  # sparse random graph: spanning tree plus extra edges
        rng = random.Random(seed * 7 + 1)
        for i in range(1, n): link(i, rng.randrange(i))
        for _ in range(n // 2): link(*rng.sample(range(n), 2))
    return [sorted(s) for s in nb]


def fault_region(shape, nb, rng, side=10):
    if shape in ("square", "line", "L") and all(len(x) <= 4 for x in nb):
        x, y = rng.randrange(side - 3), rng.randrange(side - 3)
        cells = {"square": [(0, 0), (1, 0), (0, 1), (1, 1)],
                 "line": [(0, 0), (1, 0), (2, 0), (3, 0)],
                 "L": [(0, 0), (0, 1), (0, 2), (1, 2)]}[shape]
        region = [(y + dy) * side + x + dx for dx, dy in cells]
        if all(any(b in nb[a] for b in region) for a in region):
            return set(region)
    size = rng.randint(3, 8)          # random connected cluster
    region = {rng.randrange(len(nb))}
    while len(region) < size:
        region.add(rng.choice(sorted({b for a in region for b in nb[a]} - region)))
    return region


def make_case(graph, shape, seed, steps=1, warm=6, low=56, size=None):
    """Return (neighbours, list of reading snapshots, set of faulty nodes)."""
    rng = random.Random(f"{graph}-{shape}-{seed}")
    nb = make_graph(graph, seed)
    region = fault_region(shape, nb, rng)
    if size:                          # stress test: force a tiny fault region
        a = rng.randrange(len(nb))
        region = {a, *rng.sample(nb[a], min(size - 1, len(nb[a])))}
    rest = [i for i in range(len(nb)) if i not in region]
    severe = set(rng.sample(rest, 5))
    rest = [i for i in rest if i not in severe]
    frames = []
    for _ in range(steps):
        r = [rng.gauss(40, 2) for _ in nb]
        for i in severe: r[i] = rng.uniform(72, 85)
        for i in region: r[i] = rng.uniform(low, 64)
        glitches = rng.sample(rest, 6 + warm)          # healthy, one step only
        for i in glitches[:6]: r[i] = rng.uniform(68, 78)   # hot spike
        for i in glitches[6:]: r[i] = rng.uniform(56, 64)   # warm glitch
        frames.append(r)
    return nb, frames, region | severe


# Each method returns (set of alarmed nodes, operation count).
def local(nb, r, t):
    return {i for i, x in enumerate(r) if x >= t}, len(r)


def neighbour_rule(nb, r, mild, k):
    out, ops = set(), 0
    for i, x in enumerate(r):
        ops += 1
        if x >= mild:
            ops += len(nb[i])
            if sum(r[j] >= mild for j in nb[i]) >= k: out.add(i)
    return out, ops


def two_path(nb, r, severe, mild, k):
    out, ops = set(), 0
    for i, x in enumerate(r):
        ops += 1
        if x >= severe: out.add(i)
        elif x >= mild:
            ops += len(nb[i])
            if sum(mild <= r[j] < severe for j in nb[i]) >= k: out.add(i)
    return out, ops


def acc_cluster(nb, r, severe, mild, size):
    """Severe reading: alarm. Mild reading: wake mild neighbours, grow the region
    until nothing new wakes, alarm if the region has at least `size` nodes."""
    out, ops, seen = set(), 0, set()
    for i, x in enumerate(r):
        ops += 1
        if x >= severe: out.add(i)
        elif x >= mild and i not in seen:
            stack, region = [i], []
            seen.add(i)
            while stack:
                a = stack.pop()
                region.append(a)
                for b in nb[a]:
                    ops += 1
                    if b not in seen and mild <= r[b] < severe:
                        seen.add(b); stack.append(b)
            if len(region) >= size: out.update(region)
    return out, ops


GRID3 = [(s, m, k) for s in (65, 68, 70, 72, 76, 79) for m in (50, 53, 55, 58) for k in (1, 2, 3, 4)]
METHODS = {
    "Local threshold": (local, [(t,) for t in (55, 60, 65, 68, 70, 72, 76, 79)]),
    "Neighbour rule": (neighbour_rule, [(m, k) for m in (50, 53, 55, 58) for k in (1, 2, 3)]),
    "Two-path rule": (two_path, GRID3),
    "ACC cluster": (acc_cluster, GRID3),
}


def score(alarm, truth):
    tp = len(alarm & truth)
    p = tp / len(alarm) if alarm else 0.0
    rc = tp / len(truth)
    return p, rc, (2 * p * rc / (p + rc) if tp else 0.0)


def run(fn, params, case, persist):
    nb, frames, truth = case
    results = [fn(nb, r, *params) for r in frames]
    ops = sum(o for _, o in results)
    if persist:   # 2 of the last 3 snapshots
        last = [a for a, _ in results[-3:]]
        alarm = {i for i in range(len(nb)) if sum(i in a for a in last) >= 2}
    else:
        alarm = results[-1][0]
    return score(alarm, truth) + (ops,)


def study(title, steps, persist):
    keys = [(g, s) for g in GRAPHS for s in SHAPES]
    tune = [make_case(g, s, seed, steps) for g, s in keys for seed in TUNE]
    test = {k: [make_case(*k, seed, steps) for seed in TEST] for k in keys}
    rows = {}
    print(f"\n=== {title} ===")
    print(f"{'Method':<17}{'Prec':>6}{'Recall':>8}{'F1':>7}{'std':>6}{'Ops':>6}  params")
    for name, (fn, grid) in METHODS.items():
        best = max(grid, key=lambda p: st.mean(run(fn, p, c, persist)[2] for c in tune))
        rows[name] = {k: [run(fn, best, c, persist) for c in test[k]] for k in keys}
        flat = [x for k in keys for x in rows[name][k]]
        m = [st.mean(x[i] for x in flat) for i in range(4)]
        print(f"{name:<17}{m[0]:>6.3f}{m[1]:>8.3f}{m[2]:>7.3f}"
              f"{st.pstdev(x[2] for x in flat):>6.3f}{m[3]:>6.0f}  {best}")
    print("F1 of ACC cluster minus Two-path rule, same cases (mean, 95% interval):")
    for k in keys:
        d = [a[2] - b[2] for a, b in zip(rows["ACC cluster"][k], rows["Two-path rule"][k])]
        half = 1.96 * st.stdev(d) / len(d) ** 0.5
        print(f"  {k[0]:<7}{k[1]:<8}{st.mean(d):+.3f}  [{st.mean(d)-half:+.3f}, {st.mean(d)+half:+.3f}]")


def stress():
    """Parameters frozen from the single-snapshot tuning; conditions changed."""
    frozen = {"Two-path rule": (two_path, (72, 50, 1)), "ACC cluster": (acc_cluster, (72, 50, 3))}
    conditions = {"as tuned": {}, "warm glitches x2": {"warm": 12}, "warm glitches x4": {"warm": 24},
                  "weaker faults 48-64": {"low": 48}, "faults of 2 nodes": {"size": 2}}
    print("\n=== Stress test (F1) ===")
    print(f"{'Condition':<22}{'Two-path':>9}{'ACC':>8}")
    for label, kw in conditions.items():
        cases = [make_case(g, s, seed, **kw) for g in GRAPHS for s in SHAPES for seed in TEST]
        f = [st.mean(run(fn, p, c, False)[2] for c in cases) for fn, p in frozen.values()]
        print(f"{label:<22}{f[0]:>9.3f}{f[1]:>8.3f}")


if __name__ == "__main__":
    study("Single snapshot", steps=1, persist=False)
    study("Five snapshots, 2-of-3 persistence filter", steps=5, persist=True)
    stress()
