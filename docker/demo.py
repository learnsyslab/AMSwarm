"""Released configurations against the authors' stored outputs, then Fig. 4 (AMSwarm vs ACADO).

The pass criterion was fixed before the first run:
  C1  AMSwarm and SCP (Continuous) with the released files: mission time within 0.1 s, arc length
      within 1 %, smoothness within 5 % of the sim_results.txt that the authors committed.
  C2  Fig. 4, antipodal exchange with 2, 4, 6, 8 agents, gamma 0.9: mission times of ACADO and of
      Ours (Quadratic) within 0.3 s of the figure, no collision; ACADO slower per agent than Ours
      for every size, and the ratio larger for 8 agents than for 2.
"""
import shutil
import sys

import numpy as np

import swarm_runs as sr

FIG4 = {"acado": {2: 6.0, 4: 8.6, 6: 8.7, 8: 9.8}, "am_qd": {2: 4.9, 4: 4.9, 6: 5.2, 8: 5.4}}
KEYS = ("mission_time", "arc_length", "smoothness", "inter_mean", "inter_min", "obs_mean",
        "obs_min", "comp_ms")


def released(label, program, ref_results, ref_data):
    root, pkg = sr.make_package({})
    code, log = sr.run(program, root)
    ref = sr.parse_results(ref_results, 10)
    print(f"[demo] {label}: exit {code}, {'SUCCESS' if 'SUCCESS' in log else 'FAILURE'}")
    if "SUCCESS" not in log:
        print(log)
        shutil.rmtree(root)
        return False
    got = sr.parse_results(pkg / "data/sim_results.txt", 10)
    for key in KEYS:
        print(f"[demo]   {key:13s} ours {got[key]:9.5f}   authors {ref[key]:9.5f}")
    a = sr.positions(pkg / "data/sim_data.txt", 10)
    b = sr.positions(ref_data, 10)
    m = min(len(a), len(b))
    print(f"[demo]   largest position difference over {m} common steps: "
          f"{np.linalg.norm(a[:m] - b[:m], axis=2).max():.5f} m")
    shutil.rmtree(root)
    return (abs(got["mission_time"] - ref["mission_time"]) < 0.1001
            and abs(got["arc_length"] / ref["arc_length"] - 1) < 0.01
            and abs(got["smoothness"] / ref["smoothness"] - 1) < 0.05)


def exchange(n):
    acado = sr.load(sr.PKG / "params/config_acado_swarm.yaml")
    root, pkg = sr.make_package({})
    _, log = sr.run(f"swarm_acado_nav_{n}", root)
    res = {"acado": sr.parse_results(pkg / f"data/acado_cbf/sim_results_acado{n}.txt", n, True)}
    geom = [acado[k] for k in ("a_drone", "b_drone", "c_drone")]
    pos = sr.positions(pkg / "data/sim_data_acado.txt", n)
    res["acado"]["ellipsoid"] = sr.min_ellipsoid(pos, *geom)
    res["acado"]["ok"] = "SUCCESS" in log
    shutil.rmtree(root)

    _, cfg = sr.paper_params("am_qd", gamma=0.9)
    cfg.update(free_space=True, num_drone=n, init_drone=acado["init_drone"],
               goal_drone=acado["goal_drone"])
    root, pkg = sr.make_package({"am": cfg})
    _, log = sr.run("swarm_am_nav", root)
    ok = "SUCCESS" in log
    res["am_qd"] = (sr.parse_results(pkg / "data/sim_results.txt", n) if ok else
                    {"mission_time": float("nan"), "comp_ms": float("nan")})
    pos = sr.positions(pkg / "data/sim_data.txt", n)
    res["am_qd"]["ellipsoid"] = sr.min_ellipsoid(pos, *geom)
    res["am_qd"]["ok"] = ok
    shutil.rmtree(root)
    return res


def main():
    c1a = released("AMSwarm (Quadratic), released file", "swarm_am_nav",
                   sr.REF / "am_quadratic_b0d8d401_sim_results.txt",
                   sr.REF / "am_quadratic_b0d8d401_sim_data.txt")
    c1b = released("SCP (Continuous), released file", "swarm_scp_nav",
                   sr.PKG / "data/sim_results.txt", sr.PKG / "data/sim_data.txt")
    print(f"[demo] C1 AMSwarm {c1a}, SCP (Continuous) {c1b}")

    ok, ratios = True, {}
    print("[demo] Fig. 4: agents, method, mission time (s) ours/figure, ms per agent, "
          "min ellipsoid test (<1: collision)")
    for n in (2, 4, 6, 8):
        res = exchange(n)
        for method in ("acado", "am_qd"):
            r = res[method]
            fig = FIG4[method][n]
            good = r["ok"] and abs(r["mission_time"] - fig) < 0.3001 and r["ellipsoid"] >= 1
            ok = ok and good
            print(f"[demo]   {n} {method:6s} {r['mission_time']:5.1f} / {fig:4.1f}   "
                  f"{r['comp_ms']:8.3f} ms   {r['ellipsoid']:6.2f}   {'ok' if good else 'OUT'}")
        ratios[n] = res["acado"]["comp_ms"] / res["am_qd"]["comp_ms"]
    print("[demo]   time ratio ACADO/Ours: " + ", ".join(f"{n}: {v:.1f}" for n, v in ratios.items()))
    c2 = ok and min(ratios.values()) > 1 and ratios[8] > ratios[2]
    print(f"[demo] C2 {c2}")
    passed = c1a and c1b and c2
    print(f"[demo] RESULT: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
