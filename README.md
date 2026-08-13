# Zone Job-Scheduler, Deadlock-Safety Engine & Secure Cloud-IoT Deployment Blueprint

A compute layer for Tata Communications' Smart City Network Operations platform:
three zone controllers (Zone-A, Zone-B, Zone-C) submit sensor-processing jobs to
a shared compute layer that decides which job runs next (Part 1 — scheduling),
keeps concurrent updates to shared state correct (Part 1 — synchronization),
grants resource requests without risking deadlock (Part 1 — deadlock safety),
and is deployable across zones securely and reliably (Part 2 — the written
deployment blueprint).

- **Part 1** — a runnable scheduling-and-safety engine, plain Python 3, standard
  library only (`threading` included).
- **Part 2** — [`docs/architecture_blueprint.md`](docs/architecture_blueprint.md),
  the written deployment design for running Part 1's engine as a secured,
  cloud-hosted, IoT-connected service across the three zones.

## Repository layout

```
jobs.py                                   Task 1 — the fixed 8-job list
scheduling/
  fcfs_sjf_srtf.py                        Task 2 — FCFS, non-preemptive SJF, SRTF
  round_robin.py                          Task 3 — Round Robin, quantum 3 and 6
  priority_aging.py                       Task 4 — Priority scheduling, with/without aging
synchronization/
  race_condition_peterson.py              Task 5 — race condition + Peterson's Algorithm
deadlock/
  bankers_algorithm.py                    Task 6 — Banker's Algorithm
memory/
  paging_segmentation.py                  Task 7 — paging + segmentation translator
docs/
  architecture_blueprint.md               Part 2 — Tasks 9-14
```

## How to run every Part 1 script

All scripts require only Python 3 (no third-party packages). Run each from
the repository root:

```bash
python scheduling/fcfs_sjf_srtf.py
python scheduling/round_robin.py
python scheduling/priority_aging.py
python synchronization/race_condition_peterson.py
python deadlock/bankers_algorithm.py
python memory/paging_segmentation.py
```

(On Windows PowerShell, the same commands work as-is with `python` on your
PATH.) `jobs.py` itself has no output to run — it's the shared fixed job
list every scheduling script above imports from the repository root.

## Task 8 — Production deployment justification

Based on the measured averages from Tasks 2-4 on this exact 8-job list:

| Algorithm | Avg. waiting time | Avg. turnaround time |
|---|---|---|
| FCFS | 17.125 | 22.625 |
| Non-preemptive SJF | 13.00 | 18.50 |
| **SRTF** | **11.50** | **17.00** |
| Round Robin (q=3, 16 switches) | 22.625 | 28.125 |
| Round Robin (q=6, 10 switches) | 20.375 | 25.875 |
| Priority, no aging | 14.125 | 19.625 |
| Priority, with aging | 17.125 | 22.625 |

**Production choice: the SJF/SRTF family.** SRTF posted the lowest average
waiting time (11.50) and lowest average turnaround time (17.00) of every
algorithm measured on this workload — sensor-processing jobs where a few
short, latency-sensitive triggers (e.g. `Z3-J01`, burst 2) shouldn't sit
behind a long-running job (e.g. `Z2-J01`, burst 9) the way they do under
FCFS.

Why the other three families are less suitable, each cited to a measured number above:

- **FCFS** — average waiting time of 17.125 is roughly 49% higher than
  SRTF's 11.50, because FCFS has no way to let a short job like `Z3-J01`
  (burst 2) cut ahead of a long one like `Z2-J01` (burst 9) that merely
  arrived earlier — it simply blocks everything behind whatever is running.
- **Round Robin** — even at its better-performing quantum (6), average
  waiting time (20.375) and average turnaround (25.875) are worse than
  every other family measured, and it pays that cost while also forcing
  10 context switches at quantum 6 (rising to 16 at quantum 3) purely on a
  fixed timer — overhead SRTF only pays when a genuinely shorter job
  actually arrives, not on every fixed tick.
- **Priority scheduling** — without aging, `Z3-J02` (the lowest-priority
  job) waits 33 ticks, the single worst individual wait of any algorithm or
  run in this project — real starvation risk for a public-safety-adjacent
  workload. Aging fixes that one job's wait (33 → 23) but doesn't come free:
  the run's average waiting time actually rises from 14.125 to 17.125,
  matching FCFS's average — aging redistributes the wait rather than
  reducing it overall, making Priority a fairness/throughput trade-off that
  this workload doesn't need to make when SRTF already wins on both fronts.