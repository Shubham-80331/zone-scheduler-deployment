

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jobs import JOBS


def tie_key(job):
    # Tie-break rule: earlier arrival_time first, then lower job_id.
    return (job["arrival_time"], job["job_id"])


def report(name, rows):
    print(f"\n--- {name} ---")
    print(f"{'job_id':8}{'arrival':>9}{'burst':>7}{'start':>7}{'finish':>8}{'wait':>7}{'turnaround':>12}")
    total_wait = 0
    total_tat = 0
    for r in rows:
        tat = r["finish"] - r["arrival_time"]
        # wait = turnaround - burst holds for both non-preemptive and preemptive
        # scheduling (SRTF can pause/resume a job several times before it
        # finishes, so "start - arrival" alone would undercount its wait).
        wait = tat - r["burst_time"]
        total_wait += wait
        total_tat += tat
        print(f"{r['job_id']:8}{r['arrival_time']:>9}{r['burst_time']:>7}{r['start']:>7}{r['finish']:>8}{wait:>7}{tat:>12}")
    n = len(rows)
    avg_wait = total_wait / n
    avg_tat = total_tat / n
    print(f"Average waiting time: {avg_wait:.2f}")
    print(f"Average turnaround time: {avg_tat:.2f}")
    return avg_wait, avg_tat


def fcfs(jobs):
    order = sorted(jobs, key=tie_key)
    t = 0
    rows = []
    for j in order:
        start = max(t, j["arrival_time"])
        finish = start + j["burst_time"]
        t = finish
        rows.append({**j, "start": start, "finish": finish})
    return rows


def sjf_nonpreemptive(jobs):
    remaining = sorted(jobs, key=tie_key)
    t = 0
    rows = []
    while remaining:
        ready = [j for j in remaining if j["arrival_time"] <= t]
        if not ready:
            t = min(j["arrival_time"] for j in remaining)
            ready = [j for j in remaining if j["arrival_time"] <= t]
        # smallest burst_time; tie -> earlier arrival_time; tie -> lower job_id
        nxt = min(ready, key=lambda j: (j["burst_time"], j["arrival_time"], j["job_id"]))
        start = max(t, nxt["arrival_time"])
        finish = start + nxt["burst_time"]
        rows.append({**nxt, "start": start, "finish": finish})
        t = finish
        remaining.remove(nxt)
    return rows


def srtf(jobs):
    remaining = {j["job_id"]: dict(j, remaining=j["burst_time"]) for j in jobs}
    t = 0
    finish_time = {}
    start_time = {}
    current = None
    # event-driven tick simulation (1-unit ticks; fine-grained enough for integer bursts)
    while remaining:
        ready = {jid: j for jid, j in remaining.items() if j["arrival_time"] <= t}
        if not ready:
            t = min(j["arrival_time"] for j in remaining.values())
            continue
        nxt_id = min(ready, key=lambda jid: (ready[jid]["remaining"], ready[jid]["arrival_time"], jid))
        if nxt_id not in start_time:
            start_time[nxt_id] = t
        remaining[nxt_id]["remaining"] -= 1
        t += 1
        if remaining[nxt_id]["remaining"] == 0:
            finish_time[nxt_id] = t
            del remaining[nxt_id]
    rows = []
    for j in jobs:
        rows.append({**j, "start": start_time[j["job_id"]], "finish": finish_time[j["job_id"]]})
    rows.sort(key=tie_key)
    return rows


if __name__ == "__main__":
    print("Tie-break rule for all three algorithms: earlier arrival_time first, then lower job_id.")
    aw1, at1 = report("FCFS", fcfs(JOBS))
    aw2, at2 = report("Non-preemptive SJF", sjf_nonpreemptive(JOBS))
    aw3, at3 = report("SRTF", srtf(JOBS))
    print(f"\nCheck ordering -> SRTF ({aw3:.2f}) < SJF ({aw2:.2f}) < FCFS ({aw1:.2f}): "
          f"{aw3 < aw2 < aw1}")
