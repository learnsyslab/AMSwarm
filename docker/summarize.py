"""Compare the JSON files of benchmark.py with the curves of Figs. 2 and 3 (values read by eye).

usage: summarize.py <directory with the JSON files>
"""
import json
import sys
from pathlib import Path

import numpy as np

AGENTS = (10, 20, 30, 40, 50)
SUCCESS = {"am_qd": (99, 87, 88, 80, 74), "am_ax": (96, 88, 81, 77, 59),
           "scp_ca": (95, 78, 69, 51, 20), "scp_on": (85, 48, 26, 8, 2)}
MISSION = {"am_qd": (5.42, 5.85, 6.43, 6.70, 7.40), "am_ax": (5.20, 5.60, 5.82, 6.23, 6.53),
           "scp_ca": (5.75, 6.58, 7.30, 7.92, 9.05), "scp_on": (6.62, 8.22, 9.12, 10.50, 8.50)}
TIME = {"am_qd": (0.39, 0.45, 0.55, 0.68, 0.88), "am_ax": (0.43, 0.46, 0.55, 0.66, 0.87),
        "scp_ca": (7.3, 12.8, 19.3, 27.5, 37.5), "scp_on": (0.76, 0.89, 1.09, 1.70, 1.63)}
FIG3 = {"mission_time": {1.0: (5.42, 5.85, 6.43, 6.70, 7.40), 0.95: (5.60, 6.42, 7.50, 8.35, 8.70),
                         0.9: (6.65, 7.62, 8.50, 9.88, 11.93)},
        "inter_mean": {1.0: (0.370, 0.275, 0.248, 0.236, 0.232),
                       0.95: (0.385, 0.290, 0.269, 0.253, 0.243),
                       0.9: (0.398, 0.304, 0.280, 0.260, 0.249)},
        "obs_mean": {1.0: (0.1565, 0.1445, 0.1405, 0.1372, 0.1365),
                     0.95: (0.1620, 0.1490, 0.1443, 0.1410, 0.1365),
                     0.9: (0.1690, 0.1542, 0.1483, 0.1453, 0.1415)}}


def wilson(k, n):
    p, z = k / n, 1.96
    mid = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (mid - half), 100 * (mid + half)


def read(folder, method, n, gamma=1.0, params="paper"):
    path = Path(folder, f"{params}_{method}_g{gamma:g}_n{n}_0.json")
    return {r["config"]: r for r in json.loads(path.read_text())} if path.exists() else None


def mean(rows, key):
    v = [r[key] for r in rows.values() if r["success"]]
    return float(np.mean(v)) if v else float("nan")


def main():
    folder = sys.argv[1]
    rates, ok = {}, {"success": True, "order": True, "mission": True, "time": True}
    print("Fig. 2: success ours [95 % interval] / figure; mission time ours / figure;"
          " time per agent over Ours (Quadratic), ours / figure")
    for i, n in enumerate(AGENTS):
        base = read(folder, "am_qd", n)
        for m in SUCCESS:
            rows = read(folder, m, n)
            if rows is None or base is None:
                print(f"  {n} {m}: no data")
                ok = dict.fromkeys(ok, False)
                continue
            k, total = sum(r["success"] for r in rows.values()), len(rows)
            lo, hi = wilson(k, total)
            rate = rates[m, n] = 100 * k / total
            t = mean(rows, "mission_time")
            ratio = mean(rows, "comp_ms") / mean(base, "comp_ms")
            a, b = abs(rate - SUCCESS[m][i]) <= 15, abs(t / MISSION[m][i] - 1) <= 0.15
            c = ratio > {"scp_ca": 10, "scp_on": 1}.get(m, 0)
            ok["success"] &= a
            ok["mission"] &= b
            ok["time"] &= c
            print(f"  {n} {m:6s} {k:3d}/{total:<3d} {rate:5.1f} [{lo:4.0f},{hi:4.0f}] / "
                  f"{SUCCESS[m][i]:3d} {'ok ' if a else 'OUT'}  {t:5.2f} / {MISSION[m][i]:5.2f} "
                  f"{'ok ' if b else 'OUT'}  {ratio:5.1f} / {TIME[m][i] / TIME['am_qd'][i]:5.1f} "
                  f"{'ok' if c else 'OUT'}")
        if n >= 20:
            order = [rates.get((m, n), np.nan) for m in ("am_qd", "scp_ca", "scp_on")]
            ok["order"] &= bool(order[0] > order[1] > order[2])
    print(f"C3 {all(ok.values())} {ok}")

    grow, near = True, True
    print("Fig. 3: gamma 1 / 0.95 / 0.9 on the configurations solved with all three; [figure]")
    for key, fig in FIG3.items():
        for i, n in enumerate(AGENTS):
            sets = [read(folder, "am_qd", n, g) for g in (1.0, 0.95, 0.9)]
            if None in sets:
                print(f"  {key} {n}: no data")
                grow = near = False
                continue
            common = [c for c in sets[2] if all(c in s and s[c]["success"] for s in sets)]
            v = [float(np.mean([s[c][key] for c in common])) for s in sets]
            f = [fig[g][i] for g in (1.0, 0.95, 0.9)]
            up = v[0] < v[1] < v[2]
            close = all(abs(x / y - 1) <= 0.15 for x, y in zip(v, f))
            grow, near = grow and up, near and close
            print(f"  {key:12s} {n} ({len(common)} runs) " + " / ".join(f"{x:.4g}" for x in v)
                  + "  [" + " / ".join(f"{x:.4g}" for x in f) + "]"
                  + f"  {'grows' if up else 'NOT monotonic'}, {'ok' if close else 'OUT'}")
    print(f"C4 {grow and near} (grows {grow}, within 15 % {near})")


if __name__ == "__main__":
    main()
