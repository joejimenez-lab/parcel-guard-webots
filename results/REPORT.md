# Parcel Guard evaluation

The [manifest](evaluation_manifest.json) identifies the tested source, configuration and JSON reports. All times refer to the Webots simulation unless stated otherwise.

## Owner-issued codes in one continuous session

The box classified **60 of 60 scenarios correctly**. It consumed 45 separate codes and the owner cleared 15 lockdowns. The controller kept the same session throughout. See [individual trials](managed_trials.csv) and [confusion matrix](webots_managed.json).

| Scenario | Correct | What the fixture did |
|---|---:|---|
| Delivery | 15/15 | Placed a parcel during courier access and waited for the bolt to lock |
| Collection | 15/15 | Removed that same parcel with a fresh owner code |
| Benign handling | 15/15 | Applied a light bump during authorized access |
| Tampering | 15/15 | Applied eight impacts and forced the door open seven times |

Each of 15 rounds shuffled three blocks using seed 20261216. Delivery and collection remained paired. After each incident the owner signed in again to clear lockdown. There were 0 false alarms across 45 non-tamper cases. A separate [security run](webots_security.json) checks denials, revocation, expiry and restart.

The 15 incidents produced 22 distinct tamper events. A forced opening can register both an impact and unauthorized door movement. The receiver deduplicates retries of the same event ID within a session.

## Delivery receipts for the owner

The [security run](webots_security.json) passed 35 assertions in 11 groups. The signed-in owner requested these records after two deliveries and one collection. Times are simulated seconds.

| Delivery event | Detected | Closed and locked | Collected | Receiver acknowledged |
|---:|---:|---:|---:|---|
| 24 | 11.040 | 12.704 | Awaiting collection | Yes |
| 17 | 3.840 | 5.504 | 7.584 | Yes |

The first collection matched the first delivery. After the second delivery, tampering invalidated the owner's session and ended tracking for that parcel. The original records survived a restart. The console offers **Save receipt** as a printable HTML file. A sensor fault, a restart or a new parcel detection also ends tracking so a later collection cannot be assigned to an earlier parcel.

## Proposal benchmark with fixed test codes

The original benchmark uses fixed fixture PINs for comparison with earlier reports. The managed scenarios above use the interactive access policy. The two sets have different protocols and should be read separately.

| Requirement | Target | Actual | Evidence |
|---|---:|---:|---|
| Balanced parcel presence | ≥48/50 | 50/50 | `webots_sensor_trials.json`, `parcel_trials.csv` |
| Balanced 4-class sequences | 15 per class, 60 total | 60 total | `classification_trials.csv` |
| Macro F1 | ≥0.90 | 1.00 | `webots_classification.json` |
| False tamper alarms | ≤2/45 non-tamper sequences | 0/45 | Confusion matrix below |
| Normal actuator cycles | ≥99/100 | 100/100 | `motor_cycles.csv` |
| Sensor sample → alert queue | ≥29/30 within 1 simulated second | 30/30 | `latency_trials.csv` |
| Offline event recovery | 10 outages × 10 events, all once | 100/100 | `outage_trials.csv` |
| Invalid/expired/used/wrong-role/replay | Zero unauthorized unlocks in 30 cases | 0/30 | `access_trials.csv` |
| Blocked latch | Fault with secured status false | Both lock and unlock directions pass | `webots_benchmark.json` |
| Five wrong codes in five minutes | 60-second cooldown | Pass, including valid code after expiry | `webots_benchmark.json` |

## Classification comparison

Rows are ground truth, columns are predictions. Every final sequence has recorded sensor motion measurements and event IDs.

| Actual / predicted | Benign motion | Delivery | Retrieval | Tamper |
|---|---:|---:|---:|---:|
| Benign Motion | 15 | 0 | 0 | 0 |
| Delivery | 0 | 15 | 0 | 0 |
| Retrieval | 0 | 0 | 15 | 0 |
| Tamper | 0 | 0 | 0 | 15 |

Context-aware controller macro F1: **1.00**. Measured motion-only baseline: **0.10**.
The motion baseline flags tamper when peak acceleration exceeds 10.2 m/s² or door travel exceeds 0.05 rad. It has no code or parcel context. The JSON report includes its confusion matrix.

## Reproducibility and sensing

- Webots R2025a, 32 ms physics/device timestep, world random seed 42.
- Separate development set: seed 5650, 60 sequences, macro F1 1.00. Final set: seed 20260930, 60 sequences. Parcel set: seed 20260931.
- Frozen parameters in `config/evaluation.json`. The manifest checks that code and parameters do not change during evaluation. The scenario sets come from the same simulator.
- The 25 overhead rays and five horizontal rays each use 0.5% relative noise. Their respective entry and exit thresholds are 0.40/0.43 m and 0.52/0.55 m. Three matching samples confirm occupancy. Final trials include boundary placements and dimensions 0.12–0.29 × 0.12–0.25 × 0.10–0.24 m.
- The overhead view scored 50/50 and the side view scored 50/50. The two views agreed in 50/50 placements. [Trial readings](parcel_trials.csv) include all 30 distances.
- Presence sensitivity 100%; specificity 100%. False negatives 0/25; false positives 0/25.
- Initial idle acceleration peak 9.811 m/s² (gravity included); impact threshold 13.0 m/s². Gravity is expected in these raw readings. Thresholds are fixed before the reported run.

## Latency interpretation

The local event queue is filled in the same Python iteration as the first sampled impact threshold crossing, so the measured sensor-to-queue delay is 0 simulated seconds in all 30 trials. This metric measures the simulator schedule. Devices sample every 32 ms and the panel updates every 96 ms. The independent Supervisor observed the alert within 0.224 simulated seconds of sending each stimulus. Network and video rendering delays are excluded from the proposal latency metric.

## Additional failure checks

- Lost ACKs cause retransmission. The independent endpoint deduplicates `(session, event ID)`; its unique receipt list is checked against all expected outage IDs.
- Motor force is disabled for both locking and unlocking fault trials while commanded targets continue to update. The two-second timeout raises a fault. Recovery requires measured bolt feedback.
- A 20-second access window closes the door automatically and confirms re-locking.
- The separate `webots_edge_cases.json` checks an obstructed door, authorization expiry while open, late parcel movement, measured recovery, early cancellation and malformed commands. Physical hinge stops bound rotation when motor torque is disabled.
- Expired-code cases include offline entry. All five attack categories have 6 independent attempts; cooldown cannot hide missing category coverage.
- 38 targeted logic regressions cover startup, interrupted debounce, non-finite feedback and JSON, exact token expiry, expired grants, door faults, early close, hysteresis, mid-stroke bolts, concurrent access, request IDs, role scope and ACK races.

## Recovery and fault checks

- 31 additional Python regressions passed, including abrupt child-process exit, persisted code use/replay/cooldown state, clock epochs, corrupted storage and failed writes.
- 8 Webots scenario groups passed: offline restart with ten impacts, reset protection, recovered ACK/retry delivery, restart during access, invalid sensor range, frozen bolt feedback, strong impact during owner access and frozen overhead readings. See [recovery evidence](webots_progress2.json).
- 69 dashboard checks passed. The panel shows saved state and recovery count, explains storage faults, and exposes restart, strong-impact and sensor-fault fixtures.
- Interactive `delivery_box.wbt` uses `.runtime/lockbox-state.json`. Checkpoints use a checksum, flushed file data and atomic replacement. A storage fault disables access. The audit JSONL remains separate.
- Recovery preserves session/event IDs, the unacknowledged outbox, consumed credentials, replay IDs and cooldown. Active access is cancelled and closure is measured before locking. A new world epoch expires old codes. A new session is rejected while events await ACK.
- A separate 35 m/s² acceleration threshold reports strong impacts even during authorized access, closing or settling. A usable accelerometer remains effective when another device is invalid. This fixed simulation threshold needs hardware calibration.
- Out-of-range readings cause sensor faults. A bolt that fails to reach its target times out during commanded motion.

## Detecting a parcel hidden from the overhead array

The fixture held the 25 overhead readings at their empty values during a courier deposit. Five independent rays crossed the box 8 cm above its floor. Their shortest reading changed when the parcel arrived.

| Stage | Shortest overhead ray (m) | Shortest side ray (m) | Views | Reported occupancy |
|---|---:|---:|---|---|
| Empty box | 0.5944 | 0.5993 | agree | empty |
| Parcel inside, overhead frozen | 0.5944 | 0.1641 | disagree | unknown |
| Overhead restored | 0.2814 | 0.1642 | agree | present |

The first mismatch blocked new grants and delivery confirmation. Eight consecutive mismatches raised a fault and cancelled active access. The door closed and the bolt locked. The controller denied a new access request and recorded no delivery. Three matching samples restored occupancy sensing. With the grant cancelled, the newly visible parcel triggered a tamper event. The recovery fixture used fixed credentials for the subsequent collection. The interactive policy additionally requires owner review and lockdown clearance.

## One tamper record after a lost acknowledgment

- The simulated receiver commits each alert to SQLite under its (session, event ID) key before sending an ACK. The stored alert is the notification record.
- Webots dropped the ACK after the tamper alert was stored, paused the link, and restarted both controller processes. Before the link resumed, the sender still had the alert pending and the receiver still had its original receipt.
- After the link resumed, Webots observed **1 duplicate packet, 1 durable tamper alert, 1 sender acknowledgment, and 0 alerts pending**. See `webots_alert_recovery.json`.

### Interruptions during receipt storage

The [receiver tests](alert_receiver.json) passed all 7 cases. In two cases a child running both endpoints exited without cleanup. SQLite had inserted the row in the first case and had committed it in the second. After restarting from disk, the sender retried the same alert. Lockdown persisted in both cases.

| Exit point | Receipts before retry | Receipts after retry | Sender acknowledgments for the alert | Events still queued |
|---|---:|---:|---:|---:|
| Before commit | 0 | 1 | 1 | 0 |
| After commit, before acknowledgment | 1 | 1 | 1 | 0 |

A blocked commit and a conflicting payload with the same event identity both prevented acknowledgment. These checks exercise software interruptions with the local stores intact.

## Scope and limitations

The interactive owner workflow passed 34 Python security tests. Owner sessions expire after 300 simulated seconds and end at restart or tamper. Lockdown revokes prior codes. Clearance requires a fresh sign-in, consistent parcel readings, measured closure and locking. Shared telemetry excludes the password, session token and plaintext access codes. The host still has access to local secrets and fixture controls.

These experiments cover one simulated parcel box. The controller reads devices while separate Supervisors arrange the scene. Both sensor views can miss the same object, and disagreement alone cannot identify the faulty device. The tests assume both local stores survive a restart. Physical power loss, forced entry, actual networking and delivery to a phone remain untested.

## Demonstration

The [one-minute demo on slide 21](../output/final/Parcel%20Guard%20-%20Webots%20Demo.mp4) shows the controls, a sensor disagreement and alert recovery. The earlier [18-second recovery clip](../output/final/Parcel%20Guard%20-%20Tamper%20Alert%20Recovery.mp4) shows just the lost acknowledgment and retry. The [class guide](../docs/FINAL_PRESENTATION_GUIDE.md) explains the footage and the current controls.
