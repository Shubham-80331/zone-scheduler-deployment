# Cloud, Security & IoT Deployment Blueprint

This document describes how the scheduler and Banker's-Algorithm engine built
in Part 1 (`jobs.py` plus the scripts in `scheduling/`, `synchronization/`,
`deadlock/`, and `memory/` — referred to throughout as **"the Part 1 engine"**)
would be deployed as a secured, cloud-hosted, IoT-connected service across
Zone-A, Zone-B, and Zone-C. No cloud resource described here is actually
provisioned; this is a design exercise.

## Task 9 — Distributed architecture and communication plan

**Architecture: Client-Server.** The three zone controllers act as clients
that submit sensor-processing jobs to a central **Cloud Platform Layer**
running the Part 1 engine, which acts as the server; the Smart City
Operations dashboard is a second class of client that reads processed
status, alerts, and safety-check results from that same central engine.

Justification, using three of the four required criteria:

- **Transparency.** A zone controller only needs to know the Cloud Platform
  Layer's endpoint — it never needs to know about the other two zones or
  how the dashboard consumes data. This mirrors how the Part 1 engine
  already treats `zone` as pure metadata (see `jobs.py`'s docstring) rather
  than something the scheduling logic itself branches on.
- **Scalability.** Because all scheduling decisions are centralized in one
  engine, the Cloud Platform Layer can be scaled independently (more
  compute behind the same engine) without any change to how zone
  controllers or the dashboard talk to it.
- **Single point of failure.** Centralizing the Part 1 engine into one
  logical server is this architecture's clearest weakness — if it goes
  down, all three zones lose scheduling. This is acknowledged here and
  mitigated in Task 11 (availability control) rather than solved by the
  architecture choice itself; a P2P design would avoid a single choke
  point but would also mean re-deriving Banker's-Algorithm-safe resource
  state consistently across three independent peers, which is a harder
  problem than this workload needs.

**Data flows:**

- **(a) Zone controller → dashboard, real-time public-safety alert:**
  **asynchronous**, over **MQTT**. A public-safety alert must reach the
  dashboard (and potentially other subscribers, like an audit log) with low
  latency without the zone controller blocking on a response; MQTT's
  publish/subscribe model over a lightweight broker fits that, and is
  designed for exactly this kind of small, frequent, latency-sensitive
  message from constrained field devices.
- **(b) Zone controller → archival, full day's sensor log upload:**
  **synchronous**, over **HTTPS**. This is a large, non-time-critical bulk
  transfer where the zone controller needs a definite delivery
  confirmation (success/failure of the upload) before it can safely clear
  local storage; a synchronous HTTPS PUT to an archival storage endpoint
  gives that request/response guarantee, which a fire-and-forget
  asynchronous channel like MQTT does not.

## Task 10 — VPC-based network boundary

**Design: one VPC per zone, plus one VPC for the Cloud Platform Layer** —
`VPC-Zone-A`, `VPC-Zone-B`, `VPC-Zone-C`, and `VPC-Cloud-Platform` (the VPC
that hosts the Part 1 engine). Each zone VPC is privately connected to
`VPC-Cloud-Platform` only (via VPC peering or a transit gateway
attachment); **no zone VPC is peered directly with another zone VPC.**

Justified by:

- **Logical isolation.** Putting each zone in its own VPC means Zone-A's
  resources sit in a network with no route at all to Zone-B or Zone-C by
  default — isolation is the default state, not something bolted on
  afterward.
- **Customizability.** Each zone's VPC can have its own subnet layout,
  route tables, and security-group rules tuned to that zone's own device
  mix (e.g. Zone-B's VPC could run a stricter inbound rule set if it has
  more public-safety wearables) without touching the other two zones' VPCs
  at all.

**The specific control that prevents Zone-A from being reached directly by
Zone-B:** the route tables attached to `VPC-Zone-A`'s and `VPC-Zone-B`'s
subnets contain **no route to each other's CIDR block** — each zone's route
table only has a route to `VPC-Cloud-Platform`. Because a VPC peering
connection (or transit-gateway route) between Zone-A and Zone-B is never
created, there is no network path between them regardless of any security
group configuration. The dashboard application is a consumer that only
ever talks to `VPC-Cloud-Platform` once a request is already permitted
through this boundary — it does not itself enforce the boundary.

## Task 11 — A control for every network-security objective

| Objective | Control | How it defends this platform |
|---|---|---|
| Protect sensitive data | AES-256 encryption at rest | Archived sensor logs and any persisted job data sitting in cloud storage stay unreadable even if the storage volume itself is ever accessed without authorization. |
| Authentication | Mutual TLS (mTLS) client certificates | Only zone controllers provisioned with a valid certificate can open a connection to the Cloud Platform Layer, so a device can't simply claim to be "Zone-B" and submit jobs into the Part 1 engine's queue. |
| Authorization | Role-based access control (RBAC) via IAM roles | Ties directly to the IAM table in Task 12 — a Zone Operator's credentials only let them act on their own zone's jobs, not read another zone's Banker's-Algorithm allocation state. |
| Prevent cyber attacks | Web Application Firewall (WAF) in front of public endpoints | Filters malicious payloads (e.g. injection attempts) out of dashboard/API traffic before it ever reaches the Part 1 engine's request handling. |
| Secure communication | TLS 1.3 on every HTTPS/MQTT link | Encrypts both data flows from Task 9 in transit, so a public-safety alert or an archival log upload can't be read or altered on the network between a zone controller and the Cloud Platform Layer. |
| Ensure availability | Load balancer + auto-scaling group in front of the Part 1 engine | Directly mitigates the single-point-of-failure weakness named in Task 9 — if one instance of the Cloud Platform Layer fails, or one zone spikes traffic, healthy instances keep serving without the whole engine going down. |

## Task 12 — IAM role table and data-protection map

| Role | Permission set |
|---|---|
| Zone Operator | Submit jobs to their own zone's queue on the Part 1 engine; view their own zone's job status and Need/Allocation state; cannot view or act on another zone's data. |
| City Dashboard Admin | Read-only access to aggregated status, alerts, and safety-check outcomes across all three zones via the dashboard; cannot submit jobs or alter any scheduling or Banker's-Algorithm state. |
| Auditor | Read-only access to historical, already-archived logs (sensor logs, scheduling decisions, Banker's-Algorithm grant/deny records) across all zones for compliance review; no access to live job submission or in-progress scheduling state. |

**Data-state protection map**, each tied to a concrete example from this
platform:

- **At rest** — a zone's archived sensor logs sitting in cloud storage are
  protected with AES-256 server-side encryption (same control as Task 11's
  "protect sensitive data" row).
- **In transit** — a public-safety alert traveling from a zone controller
  to the dashboard (Task 9's flow (a)) is protected with TLS 1.3 over its
  MQTT connection.
- **In use** — the Banker's-Algorithm safety check itself, running in
  memory on the Cloud Platform Layer while it evaluates a resource request
  against `AVAILABLE`, `MAX_NEED`, and `ALLOCATION` (as in
  `deadlock/bankers_algorithm.py`), is protected by running the Part 1
  engine inside an isolated container/enclave so no other process on the
  same host can read those in-memory matrices.

## Task 13 — IoT connectivity and architecture layers

**Sensor/device types matched to communication technology:**

- **Traffic-camera trigger** → **Wi-Fi**. Fixed installation with mains
  power available, and camera-trigger metadata benefits from Wi-Fi's
  higher throughput versus a low-power wide-area option; range is limited
  to the intersection area, which a local access point comfortably covers.
- **Environmental sensor** (e.g. air-quality/temperature) → **LoRaWAN**.
  Battery-powered and reporting infrequently, so LoRaWAN's long range
  (kilometers) and very low power draw fit a device that needs to run for
  years unattended, spread across a wide zone, sending small payloads.
- **Wearable public-safety device** → **NB-IoT**. Worn by mobile personnel
  who move across and between zones, so it needs cellular-style wide-area
  coverage rather than a fixed access point, with better power efficiency
  than a full 5G modem for a device that isn't streaming high-bandwidth
  data.

**This platform's components mapped to all six IoT architecture layers:**

| Layer | This platform's component |
|---|---|
| Physical Environment | The city itself — Zone-A, Zone-B, and Zone-C's streets, public spaces, and air being monitored. |
| Perception/Device | The traffic-camera triggers, environmental sensors, and public-safety wearables generating raw readings. |
| Gateway | A per-zone gateway (Wi-Fi access point / LoRaWAN gateway) that aggregates that zone's device traffic before forwarding it on. |
| Network Communication | The Wi-Fi/LoRaWAN/NB-IoT links plus each zone controller's onward MQTT/HTTPS connection described in Task 9. |
| Cloud Platform | **The Part 1 engine** — `jobs.py` and the scheduling, synchronization, deadlock, and memory scripts — running centrally as the Cloud Platform Layer that decides which sensor-processing job runs next and keeps resource grants safe. |
| Application | The Smart City Operations dashboard, where operators and auditors view job status, alerts, and historical logs. |

## Task 14 — Threats and mitigations

- **Threat: device spoofing.** A rogue device impersonates a zone
  controller and injects bogus jobs into the Part 1 engine's queue.
  **Mitigation:** the mTLS client-certificate authentication from Task 11 —
  only devices holding a provisioned certificate can open a connection in
  the first place.
- **Threat: DDoS against the Cloud Platform Layer.** Because Task 9's
  Client-Server design centralizes scheduling in one logical engine, a
  flood of junk requests could starve real public-safety alerts of
  processing time. **Mitigation:** rate limiting at the VPC edge combined
  with the load-balancer/auto-scaling control from Task 11, which absorbs
  legitimate load spikes while a WAF and rate limits drop attack traffic
  before it reaches the engine.
- **Threat: data exfiltration of archived sensor logs.** An attacker with
  a leaked credential attempts to download a full zone's archived sensor
  logs from cloud storage. **Mitigation:** the IAM least-privilege roles
  from Task 12 (e.g. an Auditor's read-only, zone-scoped access) combined
  with the at-rest encryption from Task 12, so a single leaked credential
  alone isn't enough to decrypt or reach data outside its scoped role.