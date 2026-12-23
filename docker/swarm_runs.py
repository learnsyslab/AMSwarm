"""Run the AMSwarm executables on parameter files written to a temporary package directory.

The programs find params/ and data/ with ros::package::getPath("amswarm"), so a temporary
directory with a package.xml placed first in ROS_PACKAGE_PATH redirects all their input and output.
"""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import yaml

WS = Path("/catkin_ws")
PKG = WS / "src/amswarm"
BIN = WS / "devel/lib/amswarm"
REF = Path(__file__).resolve().parent / "reference"
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SUBDIR = {"am_qd": "results_am_qd", "am_ax": "results_am_ax",
          "scp_ca": "results_ca", "scp_on": "results_on"}


def load(path):
    return yaml.safe_load(Path(path).read_text())


def make_package(configs):
    root = Path(tempfile.mkdtemp(prefix="amswarm_"))
    pkg = root / "amswarm"
    (pkg / "params").mkdir(parents=True)
    (pkg / "data/acado_cbf").mkdir(parents=True)
    shutil.copy(PKG / "package.xml", pkg / "package.xml")
    for name in ("am", "scp", "acado", "sim"):
        src = PKG / f"params/config_{name}_swarm.yaml"
        cfg = configs.get(name)
        dst = pkg / f"params/config_{name}_swarm.yaml"
        if cfg is None:
            shutil.copy(src, dst)
        else:
            dst.write_text(yaml.safe_dump(cfg, default_flow_style=None))
    return root, pkg


def run(program, root, timeout=None):
    env = dict(os.environ)
    env["ROS_PACKAGE_PATH"] = f"{root}:{env.get('ROS_PACKAGE_PATH', '')}"
    env["ROS_HOME"] = str(root / "ros_home")
    out = subprocess.run([str(BIN / program)], env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, timeout=timeout, check=False)
    return out.returncode, ANSI.sub("", out.stdout.decode(errors="replace"))


def parse_results(path, n, acado=False):
    """Read a sim_results file; AM/SCP files have one more step entry than their first number."""
    d = np.loadtxt(path)
    it = int(d[0])
    steps = it if acado else it + 1
    comp = d[1:1 + steps]
    k = 1 + steps
    smooth, arc = d[k:k + n], d[k + n:k + 2 * n]
    inter = d[k + 2 * n:k + 2 * n + steps]
    tail = d[-8:] if acado else d[-10:]
    res = {"mission_time": float(tail[0]), "comp_ms": 1000 * float(comp.mean()),
           "smoothness": float(smooth.mean()), "arc_length": float(arc.mean()),
           "inter_mean": float(inter.mean()), "inter_min": float(inter.min())}
    if not acado and tail[9] < 1000:
        res["obs_mean"], res["obs_min"] = float(tail[8]), float(tail[9])
    return res


def positions(sim_data, n):
    """Executed positions (steps, n, 3): first column of every x, y, z block of sim_data."""
    first = np.loadtxt(sim_data)[:, 0]
    return first.reshape(-1, 3, n).transpose(0, 2, 1)


def min_ellipsoid(pos, a, b, c):
    """Smallest value of the paper's inter-agent collision test; below 1 is a collision."""
    scale = np.array([2 * a, 2 * b, 2 * c])
    worst = np.inf
    for i in range(pos.shape[1]):
        for j in range(i + 1, pos.shape[1]):
            v = (((pos[:, i] - pos[:, j]) / scale) ** 2).sum(axis=1)
            worst = min(worst, float(v.min()))
    return worst


def paper_params(method, gamma=1.0):
    """Parameters of Sec. IV. Start: the authors' files of commit 9d0de426 (Sept 2022)."""
    if method.startswith("am"):
        cfg = load(REF / "config_am_swarm_9d0de426.yaml")
        cfg.update(axis_wise=method == "am_ax", gamma=gamma, vel_max=1.73, max_iter=2000,
                   max_time=20)
        for key in cfg:
            if key.startswith("rho_"):
                cfg[key] = 500000
        return "am", cfg
    cfg = load(REF / "config_scp_swarm_9d0de426.yaml")
    cfg.update(on_demand=method == "scp_on", max_time=20)
    return "scp", cfg
