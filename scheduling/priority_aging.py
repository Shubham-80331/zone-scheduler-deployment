

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from jobs import JOBS


def priority_schedule(jobs, aging):
    pending = sorted(jobs, key=lambda j: (j["arrival_time"], j["job_id"]))
    arrival = {j["job_id"]: j["arrival_time"] for j in jobs}
    burst = {j["job_id"]: j["burst_time"] for j in jobs}
    base_priority = {j["job_id"]: j["priority"] for j in jobs}

    t = 0
    idx = 0
    ready = []  # job_ids that have arrived but not yet run

    def admit_up_to(tick):
        nonlocal idx
        while idx < len(pending) and pending[idx]["arrival_time"] <= tick:
            ready.append(pending[idx]["job_id"])
            idx += 1

    admit_up_to(t)

    finish_time = {}
    while ready or idx < len(pending):
        if not ready:
            t = pending[idx]["arrival_time"]
            admit_up_to(t)

        def eff_priority(jid):
            if not aging:
                return base_priority[jid]
            ticks_waited = t - arrival[jid]
            return max(1, base_priority[jid] - ticks_waited // 3)

        # lowest effective priority number wins; tie -> earlier arrival, then lower job_id
        nxt = min(ready, key=lambda jid: (eff_priority(jid), arrival[jid], jid))
        ready.remove(nxt)
        start = t
        finish = start + burst[nxt]
        t = finish
        finish_time[nxt] = finish
        admit_up_to(t)

    rows = []
    for j in jobs:
        jid = j["job_id"]
        tat = finish_time[jid] - arrival[jid]
        wait = tat - burst[jid]
        rows.append((jid, arrival[jid], burst[jid], base_priority[jid], finish_time[jid], wait, tat))
    return sorted(rows, key=lambda r: (r[1], r[0]))


def report(name, rows):
    print(f"\n--- {name} ---")
    print(f"{'job_id':8}{'arrival':>9}{'burst':>7}{'priority':>10}{'finish':>8}{'wait':>7}{'turnaround':>12}")
    for jid, a, b, p, f, w, tat in rows:
        print(f"{jid:8}{a:>9}{b:>7}{p:>10}{f:>8}{w:>7}{tat:>12}")
    longest = max(rows, key=lambda r: r[5])
    print(f"Longest-waiting job: {longest[0]} (wait={longest[5]})")
    return longest


if __name__ == "__main__":
    no_aging_rows = priority_schedule(JOBS, aging=False)
    aging_rows = priority_schedule(JOBS, aging=True)

    longest_no_aging = report("Priority — no aging", no_aging_rows)
    longest_aging = report("Priority — with aging", aging_rows)

    wait_no_aging = {r[0]: r[5] for r in no_aging_rows}
    wait_aging = {r[0]: r[5] for r in aging_rows}

    print(f"\nCheck -> no-aging longest waiter is Z3-J02: {longest_no_aging[0] == 'Z3-J02'}")
    print(f"Check -> aging longest waiter differs from Z3-J02: {longest_aging[0] != 'Z3-J02'}")
    print(f"Check -> Z3-J02 wait lower with aging ({wait_aging['Z3-J02']}) than without ({wait_no_aging['Z3-J02']}): "
          f"{wait_aging['Z3-J02'] < wait_no_aging['Z3-J02']}")