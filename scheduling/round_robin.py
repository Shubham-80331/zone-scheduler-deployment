

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from collections import deque
from jobs import JOBS


def round_robin(jobs, quantum):
    pending = sorted(jobs, key=lambda j: (j["arrival_time"], j["job_id"]))
    remaining = {j["job_id"]: j["burst_time"] for j in jobs}
    arrival = {j["job_id"]: j["arrival_time"] for j in jobs}
    burst = {j["job_id"]: j["burst_time"] for j in jobs}

    queue = deque()
    t = 0
    idx = 0

    def admit_arrivals_at(tick):
        nonlocal idx
        while idx < len(pending) and pending[idx]["arrival_time"] == tick:
            queue.append(pending[idx]["job_id"])
            idx += 1

    admit_arrivals_at(t)

    dispatch_sequence = []
    finish_time = {}

    while queue or idx < len(pending):
        if not queue:
            t = pending[idx]["arrival_time"]
            admit_arrivals_at(t)
        job_id = queue.popleft()
        run_len = min(quantum, remaining[job_id])
        for _ in range(run_len):
            t += 1
            remaining[job_id] -= 1
            # A job that arrives exactly when this quantum expires joins the
            # queue before the expiring job is re-added (checked below).
            admit_arrivals_at(t)
        dispatch_sequence.append(job_id)
        if remaining[job_id] > 0:
            queue.append(job_id)
        else:
            finish_time[job_id] = t

    switches = sum(
        1 for i in range(1, len(dispatch_sequence))
        if dispatch_sequence[i] != dispatch_sequence[i - 1]
    )

    total_wait = 0
    total_tat = 0
    rows = []
    for j in jobs:
        jid = j["job_id"]
        tat = finish_time[jid] - arrival[jid]
        wait = tat - burst[jid]
        total_wait += wait
        total_tat += tat
        rows.append((jid, arrival[jid], burst[jid], finish_time[jid], wait, tat))

    n = len(jobs)
    return {
        "rows": sorted(rows, key=lambda r: (r[1], r[0])),
        "avg_wait": total_wait / n,
        "avg_tat": total_tat / n,
        "dispatch_slices": len(dispatch_sequence),
        "context_switches": switches,
        "dispatch_sequence": dispatch_sequence,
    }


def report(quantum):
    res = round_robin(JOBS, quantum)
    print(f"\n--- Round Robin (quantum={quantum}) ---")
    print(f"{'job_id':8}{'arrival':>9}{'burst':>7}{'finish':>8}{'wait':>7}{'turnaround':>12}")
    for jid, a, b, f, w, tat in res["rows"]:
        print(f"{jid:8}{a:>9}{b:>7}{f:>8}{w:>7}{tat:>12}")
    print(f"Average waiting time: {res['avg_wait']:.2f}")
    print(f"Average turnaround time: {res['avg_tat']:.2f}")
    print(f"Dispatch slices: {res['dispatch_slices']}")
    print(f"Context switches (different job started running): {res['context_switches']}")
    print(f"Dispatch sequence: {res['dispatch_sequence']}")
    return res


if __name__ == "__main__":
    r3 = report(3)
    r6 = report(6)
    print(
        "\nOverhead conclusion: theory predicts quantum=3 causes more real-OS "
        f"context-switch overhead than quantum=6, since this run produced "
        f"{r3['context_switches']} switches at quantum=3 versus only "
        f"{r6['context_switches']} at quantum=6 for the same job list — a "
        "smaller quantum forces the scheduler to change jobs more often, and "
        "each of those switches costs real time in an actual OS (save/restore "
        "state, TLB/cache flush) that this zero-cost simulation doesn't charge for."
    )