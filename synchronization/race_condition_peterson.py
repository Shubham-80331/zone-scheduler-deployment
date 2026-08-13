

import threading
import time


def worker_unsynced(counter, delta):
    # Classic read-modify-write with a deliberate gap between the read and
    # the write, so the other thread's read/write can interleave in between.
    value = counter[0]
    time.sleep(0.001)
    counter[0] = value + delta


def run_unsynced_once():
    counter = [100]
    t1 = threading.Thread(target=worker_unsynced, args=(counter, -40))
    t2 = threading.Thread(target=worker_unsynced, args=(counter, 25))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    return counter[0]


class PetersonLock:
    """Standard two-thread Peterson's Algorithm using flag[] and turn."""

    def __init__(self):
        self.flag = [False, False]
        self.turn = 0

    def acquire(self, i):
        j = 1 - i
        self.flag[i] = True
        self.turn = j
        while self.flag[j] and self.turn == j:
            pass  # busy-wait

    def release(self, i):
        self.flag[i] = False


def worker_peterson(lock, i, counter, delta):
    lock.acquire(i)
    value = counter[0]
    time.sleep(0.001)
    counter[0] = value + delta
    lock.release(i)


def run_peterson_once():
    counter = [100]
    lock = PetersonLock()
    t1 = threading.Thread(target=worker_peterson, args=(lock, 0, counter, -40))
    t2 = threading.Thread(target=worker_peterson, args=(lock, 1, counter, 25))
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    return counter[0]


if __name__ == "__main__":
    print("Zone-B compute-credit counter starts at 100; thread A subtracts 40 "
          "(completed job), thread B adds 25 (SLA-breach reimbursement); "
          "arithmetically correct final value is 85.\n")

    print("--- Without synchronization (5 runs) ---")
    unsynced_results = [run_unsynced_once() for _ in range(5)]
    for i, r in enumerate(unsynced_results, 1):
        print(f"Run {i}: final value = {r}")
    print(f"All runs == 85? {all(r == 85 for r in unsynced_results)} "
          f"(race condition observable: {any(r != 85 for r in unsynced_results)})")

    print("\n--- With Peterson's Algorithm (5 runs) ---")
    peterson_results = [run_peterson_once() for _ in range(5)]
    for i, r in enumerate(peterson_results, 1):
        print(f"Run {i}: final value = {r}")
    print(f"All runs == 85? {all(r == 85 for r in peterson_results)}")