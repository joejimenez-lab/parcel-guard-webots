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
The baseline predicts tamper if the recorded acceleration peak exceeds 10.2 m/s² or the recorded door angle varies by >0.05 rad. It has no code or parcel context. Its predictions are computed per trial from measured traces; its confusion matrix is saved in JSON. It is a simple reference baseline, not an optimized competing classifier.

## Reproducibility and sensing

- Webots R2025a, 32 ms physics/device timestep, world random seed 42.
- Separate development set: seed 5650, 60 sequences, macro F1 1.00. Final set: seed 20260930, 60 sequences. Parcel set: seed 20260931.
- Frozen parameters in `config/evaluation.json`. The manifest checks that code and parameters do not change during evaluation. These are separate generated scenario sets, not independent real-world data.
- 25 generic distance rays, Gaussian relative standard deviation 0.5%, enter/exit thresholds 0.40/0.43 m, three stable samples. Final trials include boundary placements and dimensions 0.12–0.29 × 0.12–0.25 × 0.10–0.24 m.
- Presence sensitivity 100%; specificity 100%. False negatives 0/25; false positives 0/25.
- Initial idle acceleration peak 9.811 m/s² (gravity included); impact threshold 13.0 m/s². Gravity is expected in these raw readings. Thresholds are fixed before the reported run.

## Latency interpretation

The local event queue is filled in the same Python iteration as the first sampled impact threshold crossing, so the measured sensor-to-queue delay is 0 simulated seconds in all 30 trials. This is a discrete-time scheduling result, not a claim of zero physical or network latency. Device sampling is 32 ms; dashboard/status publishing is 96 ms. The independent Supervisor observed the alert within 0.224 simulated seconds of sending each stimulus. Network and video rendering delays are excluded from the proposal latency metric.

## Additional failure checks

- Lost ACKs cause retransmission. The independent endpoint deduplicates `(session, event ID)`; its unique receipt list is checked against all expected outage IDs.
- Motor force is disabled for both locking and unlocking fault trials while commanded targets continue to update. The two-second timeout raises a fault. Recovery requires measured bolt feedback.
- A 20-second access window closes the door automatically and confirms re-locking.
- The separate `webots_edge_cases.json` checks an obstructed door, authorization expiry while open, late parcel movement, measured recovery, early cancellation and malformed commands. Physical hinge stops bound rotation when motor torque is disabled.
- Expired-code cases include offline entry. All five attack categories have 6 independent attempts; cooldown cannot hide missing category coverage.
- 38 targeted logic regressions cover startup, interrupted debounce, non-finite feedback and JSON, exact token expiry, expired grants, door faults, early close, hysteresis, mid-stroke bolts, concurrent access, request IDs, role scope and ACK races.

## Recovery and fault checks

- 26 additional Python regressions passed, including abrupt child-process exit, persisted code use/replay/cooldown state, clock epochs, corrupted storage and failed writes.
- 7 Webots scenario groups passed: offline restart with ten impacts, reset protection, recovered ACK/retry delivery, restart during access, invalid sensor range, frozen bolt feedback and strong impact during owner access. Details: `webots_progress2.json`.
- 48 dashboard checks passed. The panel shows saved state and recovery count, explains storage faults, and exposes restart, strong-impact and sensor-fault fixtures.
- Interactive `delivery_box.wbt` uses `.runtime/lockbox-state.json`. Checkpoints use a checksum, flushed file data and atomic replacement. A storage fault disables access. The audit JSONL remains separate.
- Recovery preserves session/event IDs, the unacknowledged outbox, consumed credentials, replay IDs and cooldown. Active access is cancelled and closure is measured before locking. A new world epoch expires old codes. A new session is rejected while events await ACK.
- A separate 35 m/s² acceleration threshold reports strong impacts even during authorized access, closing or settling. A usable accelerometer remains effective when another device is invalid. This fixed simulation threshold needs hardware calibration.
- Finite but impossible distance/joint readings now cause sensor faults. Frozen bolt feedback is detected during commanded motion by the existing timeout; plausible frozen parcel readings remain unresolved.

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

The interactive owner workflow adds 31 Python security tests and 10 Webots security groups: secure default, owner password, revocation, delivery/collection, another delivery without reset, expiry, lockdown, restart persistence, fresh owner recovery and redaction. Fixed 2468/1357 codes are disabled in the interactive world. Owner sessions require only the owner password, expire after 300 simulated seconds, and are invalidated by restart or tampering. A tamper event revokes every outstanding code. A new password sign-in and measured closure/locking are required to clear lockdown; reset cannot bypass it. New eight-digit code plaintext is returned privately once; shared status and audit exports contain metadata only. Owner password verifiers use PBKDF2-HMAC-SHA256; issued codes use a keyed digest. Digest keys remain in the local private checkpoint. Owner sessions and delivery-code lifetimes use simulation time. The local UI, fixture and test reply channel are not a secure production transport.

The tests use one parcel and a simulated notification endpoint. Controller decisions use devices; only the separate Supervisor fixture knows scene coordinates. The baseline suite uses demo PINs; the default interactive workflow uses password sign-in and managed one-use codes. Cryptographic primitives do not establish production security: cloud identity, TLS and tamper-resistant local storage are outside this simulation. Local tests cover controller restarts with both stores intact. Physical power interruption, storage loss and any external notification service are outside the measured scenario. Pending delivery confirmation is cancelled on restart because uninterrupted custody cannot be inferred. Runtime JSONL is an audit export, not the recovery database. The door/bolt model demonstrates motion and feedback; it is not a forced-entry strength test. Fault detection covers non-finite/range feedback and target timeouts; plausible stuck-at parcel readings remain a limitation. No conclusions about real Wi-Fi, TLS, delivery services, outdoor weather or physical security are claimed.

## Demonstration

[Slide 20 video](../output/final/Parcel%20Guard%20-%20Tamper%20Alert%20Recovery.mp4) shows the lost acknowledgment and recovery in Webots. The console design has since changed. See the separate [class guide](../docs/FINAL_PRESENTATION_GUIDE.md) for the current controls.
