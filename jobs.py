"""
jobs.py — Task 1: Fixed job list for the Zone Job-Scheduler & Deadlock-Safety Engine.

This exact list of 8 sensor-processing jobs must not be modified (no add, remove,
reorder, or value change) — every acceptance criterion in Tasks 2-4 depends on
this exact, fixed input.

Process Control Block (PCB) fields (two of the five):
    job_id   -> Process ID (PID)
    priority -> Scheduling information (lower number = higher priority)

Simulation-only metadata (NOT PCB fields — used to drive/report the scheduling
simulations below, not part of the process's control block):
    arrival_time -> tick at which the job enters the ready queue
    burst_time   -> CPU time the job needs to complete
    zone         -> which zone controller (Zone-A/B/C) submitted the job
"""

JOBS = [
    {"job_id": "Z1-J01", "zone": "Zone-A", "arrival_time": 0, "burst_time": 8, "priority": 3},
    {"job_id": "Z1-J02", "zone": "Zone-A", "arrival_time": 1, "burst_time": 4, "priority": 1},
    {"job_id": "Z2-J01", "zone": "Zone-B", "arrival_time": 2, "burst_time": 9, "priority": 4},
    {"job_id": "Z2-J02", "zone": "Zone-B", "arrival_time": 3, "burst_time": 5, "priority": 2},
    {"job_id": "Z3-J01", "zone": "Zone-C", "arrival_time": 4, "burst_time": 2, "priority": 1},
    {"job_id": "Z3-J02", "zone": "Zone-C", "arrival_time": 5, "burst_time": 6, "priority": 5},
    {"job_id": "Z1-J03", "zone": "Zone-A", "arrival_time": 6, "burst_time": 3, "priority": 2},
    {"job_id": "Z2-J03", "zone": "Zone-B", "arrival_time": 8, "burst_time": 7, "priority": 3},
]
