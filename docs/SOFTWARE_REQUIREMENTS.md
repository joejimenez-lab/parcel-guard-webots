# Software requirements

The [written proposal](proposal/Package%20Delivery%20Security%20Box%20-%20Written%20Proposal.pdf) defines the original targets. [Acceptance evidence](../REQUIREMENTS.md) links each target to a test. The additional requirements below cover the owner-managed workflow and recovery.

## Operating environment

One courier deposits one parcel at a time. The owner creates delivery or collection codes and reviews the resulting records. A separate Webots Supervisor controls the test scene and a local receiver acknowledges event IDs. Only the test fixtures know scene coordinates and expected labels.

The simulator uses Webots R2025a, Python 3.10 or newer and a 32 ms physics step. Its controller uses the Python standard library and Webots API. Running the dashboard tests also requires Node.js and the dependencies in `demo-studio`.

## Original acceptance criteria

| ID | Requirement | Acceptance condition |
|---|---|---|
| R1 | Detect occupied and empty states across varied dimensions and positions | At least 48 correct of 50 balanced Webots trials |
| R2 | Distinguish delivery, retrieval, benign motion and suspected tamper | 15 final sequences per class, macro F1 at least 0.90, confusion matrix and measured motion reference |
| R3 | Limit false tamper alarms | At most two false alarms among all 45 non-tamper final sequences |
| R4 | Wait for bolt retraction before opening and door closure before locking | At least 99 successful cycles of 100 |
| R5 | Queue sensor alerts promptly | At least 29 of 30 within one simulated second of the first sampled threshold crossing |
| R6 | Continue offline, retain events and deduplicate retries | All 100 expected IDs processed once across ten outages, plus offline delivery and retrieval |
| R7 | Enforce role, expiry, single use, occupancy and replay rejection | Zero unauthorized unlocks in 30 invalid, expired, reused, wrong-role and replay attempts |
| R8 | Detect blocked bolt motion and require measured recovery | Both lock and unlock timeout cases pass without false secured status |
| R9 | Pause code entry after five failed credential attempts in five simulated minutes | A valid code fails during the 60-second pause and works after expiry |
| R10 | Provide local code entry, measurements, history and fixture controls | [Dashboard checks](../results/dashboard_validation.json) cover controller status and injected faults |
| R11 | Make evaluation repeatable | Separate seeds, fixed parameters, source and report hashes, JSON and CSV trials, nonzero exit on failed gates |
| R12 | Deliver the simulation, design, paper and presentation | [Classroom files and project archive](../SUBMISSION.md) |
| R13 | Confirm delivery after authorized placement, closure and locking | No delivery while open or obstructed. Removal cancels the pending transaction. |
| R14 | Reset and recover safely | Legacy resets normally require a drained queue. Managed mode rejects reset and restores incidents on restart. Locking requires measured closure. |

## Additional acceptance criteria

### Independent occupancy checks

The controller must compare 25 overhead distances with five independent horizontal distances on every sample. A new occupation state requires three consecutive matching proposals. While readings settle, the controller must hold new access requests and delivery confirmation. Eight conflicting samples in succession must cause a sensor fault, cancel current access and pending delivery, and leave working door and bolt feedback available for closure.

The [placement suite](../results/webots_sensor_trials.json) records both views. The [recovery suite](../results/webots_progress2.json) must demonstrate that a parcel behind a frozen empty overhead reading still interrupts access. It must report unknown occupancy, deny entry, reach measured locking and avoid a false delivery. Restored readings must agree for three samples. A newly visible parcel outside a valid grant must trigger tamper. The [policy checks](../results/progress2_regressions.json) cover the opposite conflict, brief disagreement, malformed side readings and managed recovery.

### Owner-managed access

A password-authenticated owner can issue or revoke eight-digit, single-use credentials. The controller accepts lifetimes of 30–3,600 simulated seconds. Each entry request must include a matching purpose and fresh request ID. Tampering ends active access, signs out the owner, revokes codes and persists lockdown. Clearance requires a new owner sign-in and measured security. Older codes remain revoked.

The [continuous evaluation](../results/webots_managed.json) must complete 15 rounds with one policy session. Each round includes delivery, collection, benign handling and a tamper event. Each authorized opening requires a fresh credential. Each incident requires owner recovery. Every trial must finish secure with an empty queue and matching sender and receiver IDs.

### Owner receipts

The receipt list must require an active owner session. Each confirmed delivery must retain the delivery event identity, detection and locking times, and acknowledgment state. Only a continuous sequence permits associating a later collection. Tampering, restart, sensor failure or another placement must end tracking while preserving completed records. The owner can save a printable HTML copy offline.

The [security run](../results/webots_security.json) must show two distinct deliveries, a collection linked to the first, a denied signed-out request, no credentials in the records and recovery after tamper and restart.

### Recovery and fault behavior

A close command, grant deadline or sensor fault ends authorization. A bolt that cannot reach its target faults after two seconds. A closing door that remains open faults after three seconds. Feedback recovery requires measured position. Severe impacts remain detectable during authorized motion and during other sensor faults when the accelerometer is usable.

A restart must retain pending event IDs, consumed codes, replay protection, cooldowns and lockdown. Recovery discards active grants and unconfirmed deliveries. Storage errors block access. The receiver may acknowledge only committed events or matching retries. A different payload with the same identity leaves the original receipt intact and receives no acknowledgment. [Restart](../results/webots_alert_recovery.json) and [interruption](../results/alert_receiver.json) trials must finish with one record for the target ID, one accepted acknowledgment and an empty sender queue.

## Scope

The model trusts the host, unencrypted checkpoint and fixture commands. The two parcel views can share a blind spot or agree on a wrong value. A conflict alone cannot identify a failed sensor. Physical tamper resistance, safe motor forces, weatherproofing, power failure, storage loss, authenticated communication and delivery to an external service remain outside the tested scope.
