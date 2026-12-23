---
venue: ICRA
year: 2023
repo: utiasDSL__AMSwarm
url: https://github.com/utiasDSL/AMSwarm
commit: fa52eba
paper: "AMSwarm: An Alternating Minimization Approach for Safe Motion Planning of Quadrotor Swarms in Cluttered Environments"
languages: C++, C
ros: ROS 1 Melodic
upstream_docker: none
replication_files: Dockerfile, docker/demo.py, docker/benchmark.py, docker/sensitivity.py, docker/summarize.py, docker/swarm_runs.py, docker/reference/, docker/results/
base_image: ros:melodic-ros-core-bionic
gpu_required: "no"
data: "bundled (released example, stored outputs, Fig. 4 scenario); the 100 random configurations per swarm size of Figs. 2 and 3 are not released and were generated with fixed seeds"
demo: "released AMSwarm and SCP (Continuous) files against the authors' stored outputs, then the 2/4/6/8-agent exchange of Fig. 4 with AMSwarm and ACADO"
run_command: docker build -t osrr/utiasdsl__amswarm:demo . && docker run --rm osrr/utiasdsl__amswarm:demo
result: partial
result_detail: "SCP (Continuous) equals the authors' stored run (6.4 s, arc 2.004 m, smoothness 2.361); AMSwarm's own stored run is missed (4.7 s against 5.5 s) and Fig. 4 holds for 2 and 4 agents only, because a 10 um shift of the starts moves AMSwarm between 4.2 and 7.3 s; random configurations (own, 10 to 100 trials): Ours (Quadratic) 97/97/92/86/87 % for 10 to 50 agents (paper 99/87/88/80/74), mission time within 15 % in 18 of 20 points, success within 15 points in 16 of 20; Fig. 3 passes; the demo prints FAIL"
fixes: "Melodic instead of Noetic (GCC 9 crashes the SCP and ACADO programs: two int functions without return); eigen-quadprog v1.1.2 from its release tarball; output folders that the programs expect are created; the paper's parameters recovered from commit 9d0de426; generator of random configurations written"
image_size: 1.35 GB
build_minutes: 8
work_minutes: 240
date: "2026-12-22"
---

## Summary

AMSwarm plans quadrotor swarm trajectories online: each agent solves its trajectory problem by alternating minimization, with collision and kinematic constraints in polar form. The repository also holds the paper's baselines, SCP with continuous and with on-demand collision avoidance and the ACADO solver. All four methods build and run on the CPU with free solvers only (eigen-quadprog and the bundled qpOASES); nothing was replaced.

The paper has no result tables, only Figs. 2, 3 and 4, and it gives no arc length or smoothness; those two were compared with the output files that the authors committed. Values "from the figure" were read by eye.

- **SCP (Continuous), released example:** equal to the authors' stored run.
- **AMSwarm, released example:** solved, but in 4.7 s against the authors' 5.5 s (C1 fails). The solver is deterministic on one build, yet very sensitive: shifting the starts by about 10 micrometres gives 4.2 to 7.3 s, and the compiler alone gives 4.7, 5.3 or 6.0 s.
- **Fig. 4 (ACADO):** 2 and 4 agents agree, 6 and 8 do not (C2 fails). ACADO is slower per agent for every size, 9 times with 2 agents and about 50 times with 8 (figure: about 5 and 33).
- **Fig. 2 (random configurations of our own):** AMSwarm's success, mission times and speed advantage agree with the paper; four of twenty success rates do not, and SCP (Continuous) is not clearly better than SCP (On-demand) at 20 and 50 agents (C3 fails).
- **Fig. 3 (barrier function parameter):** agrees for every swarm size (C4 passes).

## Repository

- `amswarm/`: ROS 1 package. `swarm_am_nav` (Ours, `axis_wise` false or true), `swarm_scp_nav` (`on_demand` false or true), `swarm_acado_nav_{2,4,6,8}`.
- HEAD is fa52eba (October 2023), which changed only the SCP goal weight and the stored output. The authors committed one output of SCP (Continuous) at HEAD and one of AMSwarm (Quadratic) at b0d8d401, both for the released 10-agent example.
- The files of the batch mode (`data/point_to_point/...`) are not in the repository, in the files of any of its commits, or in the two forks and two successor repositories checked. Neither issue (1 closed, 2 open) mentions them.
- The released `config_am_swarm.yaml` is not the paper's: kappa 10, weights 5000/150, agent radius 0.10 m, 1.5 m/s. The file at commit 9d0de426 (September 2022) has the paper's kappa 5, weights 7000/100, order 2.

## Steps

Pass criterion, written 2026-12-22 before the first run (never changed afterwards):

- **C1, authors' stored outputs.** AMSwarm (Quadratic) and SCP (Continuous) with the released files against the `sim_results.txt` that the authors committed for each (AMSwarm: commit b0d8d401; SCP: HEAD): mission time within 0.1 s, arc length within 1 %, smoothness within 5 %.
- **C2, Fig. 4.** Antipodal exchange with 2, 4, 6 and 8 agents, gamma 0.9, start and goal positions of the released `config_acado_swarm.yaml`: mission times of ACADO and of Ours (Quadratic) within 0.3 s of the figure and no collision; ACADO slower per agent than Ours for every size, with a larger ratio for 8 agents than for 2.
- **C3, Fig. 2.** Random configurations of our own (the authors' 100 per size are not released), 10 to 50 agents, four methods: success rate within 15 points of the figure for each point; Ours (Quadratic) above SCP (Continuous) above SCP (On-demand) from 20 agents on; mean mission time within 15 %; time per agent SCP (Continuous)/Ours above 10 and SCP (On-demand)/Ours above 1.
- **C4, Fig. 3.** Same configurations with gamma 1, 0.95 and 0.9: mission time, inter-agent distance and distance to obstacles grow as gamma falls, for every swarm size; values within 15 % of the figure.

The demo's PASS is C1 and C2; C3 and C4 are the long study.

1. Read the paper's figures from the page images and Sec. IV from the text. Looked through the repository history for the missing configurations: not found, but found the authors' stored outputs, the paper-era parameter files and their deleted plotting script (Figs. 2 and 3 are means over the successful runs).
2. First image on Noetic (GCC 9). `swarm_scp_nav` and the four ACADO programs ended with signal 11 (segmentation fault). The compiler warns `no return statement in function returning non-void` for `computeXYZ()` (`optim_scp_swarm.cpp:394`) and `deployAgent()` (`main_acado_nav.cpp:262`). Adding `return 0;` to both cures it on GCC 9; GCC 7 runs the sources unmodified.
3. Compared compilers on the released AMSwarm example (each run three times, identical within a build): GCC 9 on Focal 6.0 s, GCC 7 on Focal 5.3 s, GCC 7 on Bionic 4.7 s; authors 5.5 s. SCP gives 6.4 s in all three. Chose Melodic because it needs no source change and the authors' `extract_data.py` only runs with Python 2; the choice does not turn any FAIL into a PASS.
4. Parameters for Figs. 2, 3 and 4: the authors' files of commit 9d0de426, with the values of Sec. IV where they differ (1.73 m/s, 2000 iterations, rho limit 5e5). The collision sizes are the authors' (0.185/0.45 m for planning, 0.135/0.40 m for the check); the paper rounds them to 0.17/0.45 and 0.13/0.40.
5. Generator for the random configurations, in the form of the released example and the authors' picture: all agents at z = 0.5 m, goals a permutation of the starts, 16 cylinders of radius 0.13 m. The minimum distances (0.60 m between cylinders, 0.30 m between agents, 0.35 m agent to cylinder) are our choice.
6. Ran the demo three times (same results except computation times), the sensitivity test and the random study. The trial counts of the slow cases were cut for time while the study ran (planned 100 each); the criterion does not name a count.

## Result

Demo (exit code 1, FAIL):

```
[demo] AMSwarm (Quadratic), released file: exit 0, SUCCESS
[demo]   mission_time  ours   4.70000   authors   5.50000
[demo]   arc_length    ours   1.99906   authors   2.05295
[demo]   smoothness    ours   4.40938   authors   4.44802
[demo] SCP (Continuous), released file: exit 0, SUCCESS
[demo]   mission_time  ours   6.40000   authors   6.40000
[demo]   arc_length    ours   2.00390   authors   2.00408
[demo]   smoothness    ours   2.36146   authors   2.36150
[demo]   largest position difference over 64 common steps: 0.00264 m
[demo] C1 AMSwarm False, SCP (Continuous) True
[demo] C2 False
[demo] RESULT: FAIL
```

### Fig. 4, antipodal exchange, gamma 0.9

Mission time in s. "Range" is over 20 runs with the starts shifted by about 10 micrometres (`docker/results/sensitivity.log`), counting only runs that reach the goals without collision.

| Agents | ACADO figure | ours | range (solved) | Ours (Quadratic) figure | ours | range (solved) | time ratio, figure | time ratio, ours |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2 | 6.0 | 5.7 | 5.7-6.7 (14/20) | 4.9 | 4.8 | 4.7-5.1 (20/20) | about 5 | 9.2 |
| 4 | 8.6 | 8.7 | 7.1-8.7 (10/20) | 4.9 | 4.6 | 4.6-5.3 (20/20) | about 30 | 21.8 |
| 6 | 8.7 | **9.1** | 7.4-9.1 (15/20) | 5.2 | **6.1** | 5.1-6.1 (20/20) | about 70 | 27.5 |
| 8 | 9.8 | **11.7** | 8.4-11.7 (8/20) | 5.4 | **6.0** | 5.3-6.0 (20/20) | about 33 | 57.8 |

Bold: outside the 0.3 s of the criterion. Every value of the figure lies inside our range. ACADO fails in 6 to 12 of 20 shifted runs, some with trajectories that diverge (mean path lengths above 1000 m), while the program still prints SUCCESS.

### Fig. 2, random configurations, 16 obstacles

Success in % (trials) and mission time in s; ours / figure. Bold: outside the criterion.

| Agents | Ours (Quadratic) | Ours (Axiswise) | SCP (Continuous) | SCP (On-demand) |
| --- | --- | --- | --- | --- |
| 10, success | 97 (100) / 99 | 98 (100) / 96 | 82 (100) / 95 | 85 (100) / 85 |
| 20 | 97 (100) / 87 | 97 (100) / 88 | **60** (50) / 78 | **69** (100) / 48 |
| 30 | 92 (100) / 88 | 92 (100) / 81 | **45** (20) / 69 | 41 (100) / 26 |
| 40 | 86 (100) / 80 | 90 (100) / 77 | 40 (10) / 51 | 12 (50) / 8 |
| 50 | 87 (100) / 74 | **85** (100) / 59 | 10 (10) / 20 | 10 (50) / 2 |
| 10, mission time | 5.52 / 5.42 | 5.31 / 5.20 | 5.79 / 5.75 | 7.33 / 6.62 |
| 20 | 5.74 / 5.85 | 5.70 / 5.60 | 6.53 / 6.58 | 8.68 / 8.22 |
| 30 | 6.23 / 6.43 | 5.99 / 5.82 | 6.74 / 7.30 | 9.68 / 9.12 |
| 40 | 6.81 / 6.70 | 6.31 / 6.23 | 8.03 / 7.92 | 10.87 / 10.50 |
| 50 | 7.50 / 7.40 | 6.69 / 6.53 | **7.20** / 9.05 | **11.74** / 8.50 |

Time per agent over Ours (Quadratic), ours / figure, 10 to 50 agents: SCP (Continuous) 29/19, 50/28, 63/35, 107/40, 78/43; SCP (On-demand) 2.0/1.9, 2.4/2.0, 3.1/2.0, 4.4/2.5, 4.5/1.9; Ours (Axiswise) 1.0 to 1.3 / about 1. The SCP (Continuous) cases ran up to three hours after the AMSwarm ones on a shared host, so these ratios are only orders of magnitude.

The success rate of SCP (On-demand) with 30 agents is exactly at the limit (15 points). The two bold mission times rest on 1 and 5 successful runs. The 95 % intervals are in `docker/results/figures_2_3.log`; for SCP (Continuous) with 10 to 20 trials they are 40 points wide or more. The order Quadratic > Continuous > On-demand holds at 30 and 40 agents, not at 20 (60 against 69 %) and 50 (10 against 10 %).

Our other metrics for Ours (Quadratic), 10 to 50 agents, for which the paper gives no numbers: arc length 1.83, 2.01, 2.17, 2.27, 2.46 m; smoothness 3.00, 3.75, 4.97, 6.25, 7.76. The other methods are in `docker/results/benchmark_runs.log`.

### Fig. 3, Ours (Quadratic) with gamma 1 / 0.95 / 0.9

Means over the 22 to 30 configurations solved with all three values (30 tried); figure in brackets.

| Agents | Mission time (s) | Inter-agent distance (m) | Distance to obstacles (m) |
| --- | --- | --- | --- |
| 10 | 5.52 / 5.86 / 6.09 [5.42 / 5.60 / 6.65] | 0.356 / 0.373 / 0.377 [0.370 / 0.385 / 0.398] | 0.152 / 0.156 / 0.161 [0.157 / 0.162 / 0.169] |
| 20 | 5.79 / 5.91 / 6.50 [5.85 / 6.42 / 7.62] | 0.264 / 0.281 / 0.295 [0.275 / 0.290 / 0.304] | 0.142 / 0.144 / 0.147 [0.145 / 0.149 / 0.154] |
| 30 | 6.20 / 7.10 / 8.10 [6.43 / 7.50 / 8.50] | 0.247 / 0.264 / 0.271 [0.248 / 0.269 / 0.280] | 0.137 / 0.138 / 0.144 [0.141 / 0.144 / 0.148] |
| 40 | 7.12 / 7.82 / 9.34 [6.70 / 8.35 / 9.88] | 0.237 / 0.251 / 0.261 [0.236 / 0.253 / 0.260] | 0.132 / 0.136 / 0.139 [0.137 / 0.141 / 0.145] |
| 50 | 7.16 / 8.87 / 10.20 [7.40 / 8.70 / 11.93] | 0.232 / 0.241 / 0.248 [0.232 / 0.243 / 0.249] | 0.130 / 0.135 / 0.136 [0.137 / 0.137 / 0.142] |

### Findings in the code

- **Unequal stop rule.** The SCP simulator ends a run as failed at the first violated bound (`sim_scp_swarm.cpp:340`); in the AMSwarm simulator the same lines are commented out (`sim_am_swarm.cpp:378`), also in the September 2022 version. In a 30-configuration check, 0, 1 and 6 of the 29, 27 and 27 AMSwarm successes with 10, 30 and 50 agents had a violation. With the same rule AMSwarm at 50 agents would fall from 27 to 21 of 30, still far above SCP. The rule ended 4 of the 5 failed SCP (Continuous) runs with 10 agents (40 trials) and 8 of the 22 failed SCP (On-demand) runs with 30 (`docker/results/bound_violations.log`). These runs would have failed anyway: with the stop disabled in a copy of the SCP simulator, none of the 90 failed configurations of the random study that we repeated became a success (SCP (Continuous) with 10, 20 and 40 agents: 18, 20 and 6; SCP (On-demand) with 10 and 20 agents: 15 and 31). They ended in a collision or did not reach the goals in 20 s.
- **Gravity term.** With thrust limits, the residual uses `zddot + g - d cos(beta)` (`solve_position_var.cpp:1394`), but the linear cost uses `d cos(beta)` without `- g` (line 1252). Is that intended? Subtracting it changed nothing clear: 93 against 92 % success with 30 agents, mission time 5.98 against 6.23 s, and a mean of 6.1 against 5.4 s over the 20 shifted runs of the released example.
- `swarm_acado_nav_*` always prints SUCCESS, also after 20 s without reaching the goals.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/utiasDSL__AMSwarm.git
cd utiasDSL__AMSwarm
docker build -t osrr/utiasdsl__amswarm:demo .
docker run --rm osrr/utiasdsl__amswarm:demo

# Figs. 2 and 3: one call per method (am_qd, am_ax, scp_ca, scp_on), swarm size and gamma
mkdir -m 777 out
docker run --rm -v "$PWD/out:/out" -e OUT_DIR=/out \
  osrr/utiasdsl__amswarm:demo python3 /opt/demo/benchmark.py --method scp_ca --agents 20 --trials 50
docker run --rm -v "$PWD/out:/out" \
  osrr/utiasdsl__amswarm:demo python3 /opt/demo/summarize.py /out

# spread under 10 micrometre shifts of the starts
docker run --rm osrr/utiasdsl__amswarm:demo \
  python3 /opt/demo/sensitivity.py 20
```

The demo takes about a minute. The random study took about three hours, most of it SCP (Continuous) with 30 to 50 agents.

## Limitations / notes

- The random configurations are ours. Whether the authors' are harder (their AMSwarm success falls faster with the swarm size) is not known.
- SCP (Continuous) was run on 20, 10 and 10 configurations for 30, 40 and 50 agents.
- Containers had 3 CPUs on a shared host, builds used 3 jobs. The authors used 8 cores, so only time ratios are compared.
- The Crazyflie experiments of Sec. V need hardware and were not attempted.
- `-Ofast` in the upstream `CMakeLists.txt` allows reordering of floating-point operations; together with the sensitivity above, other compilers or CPUs may give other mission times.

## Reviewer note (2026-12-22)

- Result `partial` confirmed. All success rates, mission times and the values of Fig. 3 were recomputed from the raw JSON files with a separate script and agree with the tables. The criterion was in this log before the first run (19:49).
- The methods were not all tried on the same number of configurations. On identical ones (the first 100 / 50 / 20 / 10 / 10 for 10 to 50 agents) the success rates are: Ours (Quadratic) 97 / 98 / 85 / 70 / 100 %, Ours (Axiswise) 98 / 98 / 95 / 90 / 90 %, SCP (Continuous) 82 / 60 / 45 / 40 / 10 %, SCP (On-demand) 85 / 74 / 35 / 10 / 10 %. The main claim of the paper, that AMSwarm succeeds much more often than SCP in large swarms, holds on these too.
- The unequal stop rule of the two simulators was confirmed in the source.
