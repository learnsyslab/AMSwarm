"""Random point-to-point transitions of Figs. 2 and 3 with the authors' batch mode (read_config).

The authors' 100 configurations per swarm size are not released. These are generated in the same
form as the released example (all agents at z = 0.5 m, goals a permutation of the starts, 16
cylinders of radius 0.13 m); the seeds are fixed, so every method sees the same configurations.
"""
import argparse
import json
import os
import shutil
from pathlib import Path

import numpy as np

import swarm_runs as sr

NOBS = 16


def sample(rng, count, lim, gap, others, other_gap):
    pts = []
    for _ in range(20000):
        p = rng.uniform(-lim, lim, 2)
        if all(np.hypot(*(p - q)) >= gap for q in pts) and \
                all(np.hypot(*(p - q)) >= other_gap for q in others):
            pts.append(p)
            if len(pts) == count:
                return pts
    return None


def configuration(n, index):
    rng = np.random.RandomState([2023, n, index])
    while True:
        obs = sample(rng, NOBS, 1.65, 0.60, [], 0)
        if obs is None:
            continue
        start = sample(rng, n, 1.85, 0.30, obs, 0.35)
        if start is not None:
            break
    start = np.round(np.column_stack([start, np.full(n, 0.5)]), 3)
    goal = start[rng.permutation(n)]
    obs = np.round(np.column_stack([obs, np.zeros(NOBS)]), 3)
    dim = np.tile([0.13, 0.13, 10.0], (NOBS, 1))
    return np.vstack([start, goal, obs, dim])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=sorted(sr.SUBDIR), required=True)
    ap.add_argument("--agents", type=int, required=True)
    ap.add_argument("--trials", type=int, default=100)
    ap.add_argument("--first", type=int, default=0)
    ap.add_argument("--gamma", type=float, default=1.0)
    ap.add_argument("--params", choices=("paper", "released"), default="paper")
    args = ap.parse_args()

    if args.params == "paper":
        family, cfg = sr.paper_params(args.method, args.gamma)
    else:
        family = "am" if args.method.startswith("am") else "scp"
        cfg = sr.load(sr.PKG / f"params/config_{family}_swarm.yaml")
        if family == "am":
            cfg.update(axis_wise=args.method == "am_ax", gamma=args.gamma)
        else:
            cfg.update(on_demand=args.method == "scp_on")
    cfg.update(num_obs=NOBS, free_space=False)
    name = sr.SUBDIR[args.method]
    if family == "am" and args.gamma != 1.0:
        name = f"{name}_gamma_{args.gamma:.2g}"

    rows = []
    for i in range(args.first, args.first + args.trials):
        sim = {"num_drones": [args.agents], "read_config": True, "start_config": i,
               "end_config": i + 1, "use_model": False, "noise": [0.0, 0.0]}
        root, pkg = sr.make_package({family: cfg, "sim": sim})
        base = pkg / f"data/point_to_point/config_data/varying_agents/obs_{NOBS}"
        (base / name).mkdir(parents=True)
        np.savetxt(base / f"drone_{args.agents}_config_{i}.txt",
                   configuration(args.agents, i), fmt="%.3f")
        code, log = sr.run(f"swarm_{family}_nav", root)
        row = {"config": i, "exit": code, "success": "SUCCESS!" in log,
               "bound_warnings": log.count("bounds not satisfied")}
        if row["success"]:
            row.update(sr.parse_results(
                base / name / f"sim_results_drone_{args.agents}_config_{i}.txt", args.agents))
        else:
            for text in ("Inter-agent collision", "Obstacle-agent collision", "Goal not Reached"):
                if text in log:
                    row["reason"] = text
            # The SCP simulator stops at the first bound violation; the AMSwarm one only warns.
            if row.get("reason") == "Goal not Reached" and family == "scp" and \
                    row["bound_warnings"]:
                row["reason"] = "Stopped at a bound violation"
        rows.append(row)
        shutil.rmtree(root)

    good = [r for r in rows if r["success"]]
    tag = f"{args.params}_{args.method}_g{args.gamma:g}_n{args.agents}_{args.first}"
    mean = {k: round(float(np.mean([r[k] for r in good])), 4)
            for k in ("mission_time", "comp_ms", "arc_length", "smoothness", "inter_mean",
                      "inter_min", "obs_mean", "obs_min")} if good else {}
    fails = {}
    for r in rows:
        if not r["success"]:
            why = r.get("reason", f"exit {r['exit']}")
            fails[why] = fails.get(why, 0) + 1
    warned = sum(r["bound_warnings"] > 0 for r in good)
    print(f"[bench] {tag}: {warned} successes with bound violations; success {len(good)}/{len(rows)} {json.dumps(mean)} fails {fails}")
    out = os.environ.get("OUT_DIR")
    if out:
        Path(out, tag + ".json").write_text(json.dumps(rows))


if __name__ == "__main__":
    main()
