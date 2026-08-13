

AVAILABLE = [3, 3, 2]
MAX_NEED = {"P0": [7, 5, 3], "P1": [3, 2, 2], "P2": [9, 0, 2], "P3": [2, 2, 2]}
ALLOCATION = {"P0": [0, 1, 0], "P1": [2, 0, 0], "P2": [3, 0, 2], "P3": [2, 1, 1]}

PROCESSES = list(MAX_NEED.keys())
NUM_RESOURCES = len(AVAILABLE)


def compute_need(max_need, allocation):
    return {
        p: [max_need[p][r] - allocation[p][r] for r in range(NUM_RESOURCES)]
        for p in max_need
    }


def fits(req, avail):
    return all(req[r] <= avail[r] for r in range(NUM_RESOURCES))


def safety_check(available, need, allocation, processes):
    """Returns (is_safe, safe_sequence)."""
    work = list(available)
    finished = {p: False for p in processes}
    sequence = []
    progressed = True
    while progressed and len(sequence) < len(processes):
        progressed = False
        for p in processes:
            if not finished[p] and fits(need[p], work):
                for r in range(NUM_RESOURCES):
                    work[r] += allocation[p][r]
                finished[p] = True
                sequence.append(p)
                progressed = True
    is_safe = all(finished.values())
    return is_safe, sequence


def request(process_id, req, available, need, allocation, processes, label):
    print(f"\n--- Request: {process_id} requests {req} ({label}) ---")
    if not fits(req, need[process_id]):
        print(f"DENIED: request exceeds {process_id}'s remaining Need {need[process_id]}.")
        return
    if not fits(req, available):
        print(f"DENIED: request exceeds current Available {available}.")
        return

    # Tentatively grant, evaluated independently from the original state.
    tent_available = [available[r] - req[r] for r in range(NUM_RESOURCES)]
    tent_allocation = {p: list(allocation[p]) for p in processes}
    tent_need = {p: list(need[p]) for p in processes}
    tent_allocation[process_id] = [tent_allocation[process_id][r] + req[r] for r in range(NUM_RESOURCES)]
    tent_need[process_id] = [tent_need[process_id][r] - req[r] for r in range(NUM_RESOURCES)]

    is_safe, sequence = safety_check(tent_available, tent_need, tent_allocation, processes)
    if is_safe:
        print(f"GRANTED: resulting state is safe. Safe sequence: {sequence}")
    else:
        print("DENIED: request does not exceed Available or Need individually, "
              "but granting it would leave the system in an UNSAFE state "
              "(no safe completion sequence exists from the resulting state).")


if __name__ == "__main__":
    need = compute_need(MAX_NEED, ALLOCATION)
    print("Need matrix (Max - Allocation):")
    for p in PROCESSES:
        print(f"  {p}: {need[p]}")

    is_safe, sequence = safety_check(AVAILABLE, need, ALLOCATION, PROCESSES)
    print(f"\nInitial state safe? {is_safe}")
    print(f"Safe sequence: {sequence}")

    # (a) P1 requests [1, 0, 2] -> must be granted
    request("P1", [1, 0, 2], AVAILABLE, need, ALLOCATION, PROCESSES, "expected: GRANT")

    # (b) P0 requests [2, 0, 2] -> must be denied (evaluated independently of (a))
    request("P0", [2, 0, 2], AVAILABLE, need, ALLOCATION, PROCESSES, "expected: DENY")