"""Spread of the results when the start positions move by about 10 micrometres.

usage: sensitivity.py [trials] [case ...]; cases: am, scp, fig4_2, fig4_4, fig4_6, fig4_8
Trial 0 is the unperturbed configuration.
"""
import shutil
import sys

import numpy as np

import swarm_runs as sr

SIGMA = 1e-5


def shifted(points, trial):
    if trial == 0:
        return points
    rng = np.random.RandomState(trial)
    return (np.array(points, float) + rng.normal(0, SIGMA, (len(points), 3))).tolist()


def released(kind, trial):
    cfg = sr.load(sr.PKG / f"params/config_{kind}_swarm.yaml")
    cfg["init_drone"] = shifted(cfg["init_drone"], trial)
    root, pkg = sr.make_package({kind: cfg})
    _, log = sr.run(f"swarm_{kind}_nav", root)
    res = sr.parse_results(pkg / "data/sim_results.txt", 10) if "SUCCESS" in log else None
    shutil.rmtree(root)
    return res


def fig4(n, method, trial):
    acado = sr.load(sr.PKG / "params/config_acado_swarm.yaml")
    acado["init_drone"] = shifted(acado["init_drone"], trial)
    if method == "acado":
        root, pkg = sr.make_package({"acado": acado})
        sr.run(f"swarm_acado_nav_{n}", root)
        res = sr.parse_results(pkg / f"data/acado_cbf/sim_results_acado{n}.txt", n, True)
        pos = sr.positions(pkg / "data/sim_data_acado.txt", n)
        geom = [acado[k] for k in ("a_drone", "b_drone", "c_drone")]
        # The program prints SUCCESS in every case: check the time limit and collisions here.
        if res["mission_time"] >= acado["max_time"] - 0.01 or sr.min_ellipsoid(pos, *geom) < 1:
            res = None
    else:
        _, cfg = sr.paper_params("am_qd", gamma=0.9)
        cfg.update(free_space=True, num_drone=n, init_drone=acado["init_drone"],
                   goal_drone=acado["goal_drone"])
        root, pkg = sr.make_package({"am": cfg})
        _, log = sr.run("swarm_am_nav", root)
        res = sr.parse_results(pkg / "data/sim_results.txt", n) if "SUCCESS" in log else None
    shutil.rmtree(root)
    return res


def report(label, rows):
    good = [r for r in rows if r]
    print(f"[sens] {label}: success {len(good)}/{len(rows)}")
    if not good:
        return
    for key in ("mission_time", "arc_length", "smoothness", "comp_ms"):
        v = np.array([r[key] for r in good])
        first = f"{rows[0][key]:.4f}" if rows[0] else "failed"
        print(f"[sens]   {key:12s} unperturbed {first:>9s}  mean {v.mean():8.4f}  "
              f"min {v.min():8.4f}  median {np.median(v):8.4f}  max {v.max():8.4f}")


def main():
    trials = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    cases = sys.argv[2:] or ["am", "scp", "fig4_2", "fig4_4", "fig4_6", "fig4_8"]
    for case in cases:
        if case.startswith("fig4_"):
            n = int(case[5:])
            for method in ("am_qd", "acado"):
                report(f"Fig. 4, {n} agents, {method}", [fig4(n, method, t) for t in range(trials)])
        else:
            report(f"released {case} file", [released(case, t) for t in range(trials)])


if __name__ == "__main__":
    main()
