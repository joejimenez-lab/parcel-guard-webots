# Parcel Guard design

A parcel entering the box starts a possible delivery. The controller confirms it only when both parcel views agree, the door has closed and the bolt has engaged. The owner can look up that confirmation even if the link to the alert receiver went down during delivery.

## Who controls what

```mermaid
flowchart LR
    A[25 overhead and 5 side rays] --> B[Occupancy check]
    B --> C[Access and event policy]
    K[Hinge, bolt, accelerometer] --> C
    C --> D[Door and bolt motors, status light]
    C <--> E[Local checkpoint]
    C -->|Pending events on channel 4| F[SQLite alert receiver]
    F -->|Acknowledgments on channel 1| C
    C <-->|Local controls and owner replies| G[Robot Window]
    C -->|Fixture commands on channel 3| H[Scene Supervisor]
    H --> I[Placement, impact, obstructions]
    C -->|Status on channel 2| J[Test observers]
```

The [box controller](controllers/lockbox_controller/lockbox_controller.py) runs as an ordinary Webots Robot. It reads 33 sensors. Only the separate Supervisors can inspect scene coordinates or place a parcel. The [scene Supervisor](controllers/scene_supervisor/scene_supervisor.py) also hosts the simulated alert receiver. Test runners hold expected labels, observe status and receive private test replies on channel 5.

The Robot Window exchanges messages through Webots' WWI interface. Test controls let the operator move the parcel, block the door or bolt, inject faults and interrupt the link. The course simulation trusts the operator, host and fixture. The box has two motors, one status light and a one-parcel capacity.

## Two views of the parcel

The [world generator](scripts/generate_worlds.py) places 30 generic DistanceSensors. The five horizontal rays cross the same cavity as the 25 downward rays. Each view independently proposes an occupancy state from its shortest reading. The lookup tables model 0.5% relative noise.

| View | Geometry | Propose occupied | Propose empty |
|---|---|---:|---:|
| Overhead | 5 × 5 rays pointing down, 11 cm apart on each axis | Below 0.40 m | At least 0.43 m |
| Side | Five rays pointing along +X, 8 cm above the interior floor | Below 0.52 m | At least 0.55 m |

The coordinates on each grid axis are −22, −11, 0, 11 and 22 cm. Each side ray starts at x = −30.5 cm and one of those y coordinates. With the robot origin at z = 46 cm and the interior floor at z = 22 cm, the side beams cross at z = 30 cm.

[SensorFilter](lockbox/sensing.py) samples every 32 ms. Within the band between thresholds each view retains the last confirmed parcel state. The controller exposes four values for `parcel_check`.

| State | Cause | Control response |
|---|---|---|
| `agree` | Both views report the same candidate for three consecutive samples | Publish present or empty. Allow the policy to evaluate new access and delivery. |
| `checking` | A change is settling or one view changed ahead of the other | Show unknown occupancy. Block new grants and delivery confirmation. Allow a transfer already underway to settle. |
| `disagree` | Eight consecutive conflicting samples, or a previous conflict still awaiting three matching samples | Raise a sensor fault, cancel access and any pending delivery, and secure the box using the measured hinge and bolt. |
| `unavailable` | A missing, nonfinite or out-of-range reading | Deny access and reset stability counts. Invalid values appear as JSON null where necessary. |

Eight samples span 256 ms of sampling time. The delay lets a parcel move through one beam before reaching the other view. A sustained discrepancy leaves measured door and bolt feedback available, so a locked box keeps its bolt engaged. Restoring the array requires three consecutive matching samples. If a previously hidden parcel appears after the grant has ended, the controller logs an unapproved transfer. In managed mode the owner must review the resulting lockdown.

The [frozen-array test](results/webots_progress2.json) holds all 25 real empty-box readings while the fixture moves a parcel inside. The five independent side devices remain live. The evidence includes readings before placement, during the disagreement and after restoration. The [placement trials](results/parcel_trials.csv) include both arrays across 25 occupied and 25 empty cases.

## Position, motion and access

| Device | Interpretation |
|---|---|
| Hinge PositionSensor | Closed below 0.05 rad, open above 0.15 rad, moving between them |
| Bolt PositionSensor | Retracted at or below 6 mm, locked at or above 74 mm, moving between them |
| Door accelerometer | Largest absolute axis, with gravity included. Ordinary impact above 13 m/s². Severe impact above 35 m/s². |

Admissible ranges are 0–0.65 m for distances, −0.06–1.50 rad for the hinge and −0.02–0.10 m for the bolt. Startup and recovery require three consecutive usable samples. Status updates every 96 ms. [Configuration](config/evaluation.json) contains the thresholds, seeds and timing.

```mermaid
stateDiagram-v2
    [*] --> FAULT: wait for stable readings
    FAULT --> SECURED: resolved and lock confirmed
    SECURED --> UNLOCKING: code and all checks pass
    UNLOCKING --> OPENING: measured bolt retracted
    OPENING --> ACCESS: door open
    ACCESS --> CLOSING: close or grant expires
    CLOSING --> LOCKING: door closed
    LOCKING --> SECURED: measured bolt locked
    UNLOCKING --> FAULT: bolt timeout
    LOCKING --> FAULT: bolt timeout
    CLOSING --> FAULT: door timeout
    ACCESS --> FAULT: sustained parcel conflict
    SECURED --> LOCKDOWN: tamper
    ACCESS --> LOCKDOWN: severe impact
    LOCKDOWN --> SECURED: owner clears after checks
```

The phase describes what the controller is doing. The independent `secured` flag requires confirmed parcel readings, closed door, engaged bolt, no active grant or closing operation and no fault. A box may remain in `LOCKDOWN` after it physically secures. `UNSECURED` represents an unresolved open door.

### Codes and ownership

1. The owner signs in with a password. A salted PBKDF2-HMAC-SHA256 verifier uses 200,000 iterations. Five failed sign-ins pause management for 60 simulated seconds. A successful login issues a random in-memory session token valid for 300 simulated seconds and invalidates the previous token.
2. The owner issues an eight-digit one-use code for courier delivery or owner collection. The console offers 1, 5 or 15 minutes. The policy accepts 30–3,600 simulated seconds. The owner receives the digits once. The checkpoint stores keyed digests and metadata for up to 128 issued codes. The status feed shows recent credential metadata.
3. Access requires the code, the matching role and a fresh bounded request ID. Expiry, revocation, reuse, replay, an existing grant or an occupied box for a courier block entry. Five failed credential attempts within 300 seconds pause entry for 60 seconds. A failed role check leaves the credential unused.
4. The controller checks storage, sensor agreement, door closure, bolt engagement and faults. It marks the code used and checkpoints the grant event before opening. A failed checkpoint cancels access.
5. An unexplained opening, parcel transition or impact triggers tamper. Managed mode revokes codes, signs out the owner, cancels access and persists lockdown. A fresh owner login and measured security are necessary for clearance. Clearance leaves earlier codes revoked.

### Door and bolt sequencing

The door motor waits for measured bolt retraction before opening to 1.20 rad. The controller remembers that the door opened as it traverses the intermediate angle band. A close command or the 20-second deadline ends access immediately. The bolt waits for measured closure before extending. Obstruction of the closing door raises a fault after three seconds. A bolt missing either endpoint raises a fault after two seconds. Recovery requires measured feedback at the target.

The hinge stops at −0.02 and 1.40 rad. The motor's commanded range is 0–1.35 rad. For bolt jams, the test fixture suppresses available force and applies a brake while preserving the command. Releasing the brake restores force. These tests measure motion and feedback in Webots. They give no physical strength rating.

Ordinary impacts are evaluated outside authorized handling, expected closing motion and a 0.7-second settling interval. Strong impacts can interrupt authorized access even when another device has invalid feedback. The controller spaces impact alarms at least one second apart. Opening a door without approval can produce a distinct second event.

## From placement to an owner receipt

| Event | Trigger |
|---|---|
| Parcel detected | Empty to occupied during an approved courier opening. Delivery becomes pending. |
| Delivery | The parcel is still present, the views agree, access has ended and both position sensors confirm security. |
| Retrieval | Occupied to empty during an approved owner opening. |
| Tamper | Unexpected transfer or opening, or a qualifying impact. |
| Benign handling | The scenario contains authorized motion without a transfer or tamper event. |

The [receipt builder](lockbox/receipts.py) reads the ordered checkpoint history. Each confirmed delivery has a session, event ID, detection time, secured time and acknowledgment state. An uninterrupted owner retrieval adds the collection time. Tampering, a controller restart, a sensor fault or another parcel detection ends tracking for an open record. The confirmed delivery stays in history. A later collection cannot be attributed to that earlier parcel.

Only a valid owner session can request the receipt list. The read-only reply lists the most recent delivery first. **Save receipt** downloads a printable offline HTML snapshot. The acknowledgment on that snapshot reflects the delivery event's state when the owner retrieved the record. A local delivery may precede the receiver's acknowledgment.

## Event transport and recovery

Every event has a session namespace, increasing integer ID, timestamp, kind and reason. The sender queues events locally, then sends up to 16 pending events per batch over channel 4 at intervals of at least 0.25 simulated seconds. While offline it keeps sensing and recording. It accepts acknowledgments only while online and only for a pending integer ID in the current session.

The [receiver](lockbox/alert_receiver.py) stores each event in SQLite under the primary key `(session, event_id)`. A committed row represents the simulated notification. On retry the receiver compares the saved payload and acknowledges a match without inserting another row. A failed write or a conflicting payload receives no acknowledgment. This is a guarantee about a single event identity. A forced opening can generate distinct impact and opening events.

| Local file | Role |
|---|---|
| `.runtime/lockbox-state.json` | Sender checkpoint. Stores session, history, sequence numbers, queue, acknowledgments, codes, failures, cooldowns and lockdown. |
| `.runtime/alert-receipts.sqlite3` | Receiver's independent committed event records. |
| `results/runtime_events.jsonl` | Audit export for inspection. Recovery reads the checkpoint and receiver database. |

[StateStore](lockbox/storage.py) synchronizes a temporary file, replaces the previous checkpoint atomically and synchronizes the directory. A checksum detects accidental damage. A read or write fault blocks access. The checkpoint includes the password verifier and the code digest key. The local host can read or alter it.

The interactive world enables both stores by default. Runners use memory or isolated stores selected through `PARCEL_GUARD_STATE_PATH` and `PARCEL_GUARD_RECEIVER_PATH`. Recovery restores saved events and restrictions, cancels active grants and pending delivery confirmation, discards owner tokens and waits for stable feedback before reporting security. A new world epoch or a clock rewind invalidates old codes. Older checkpoint formats migrate while retaining issued credentials and incidents.

Managed mode rejects a policy reset. In the legacy fixture, a new session normally requires an empty queue and reissues the two fixture credentials. The reset leaves the parcel in place and waits for closure before extending the bolt.

## Evidence and limits

- The [managed runner](results/webots_managed.json) uses 15 shuffled rounds in one policy session. A delivery and collection stay paired. A benign bump and one tamper scenario complete each round. Each trial ends with measured security, a drained queue and matching endpoint and sender IDs.
- The [security runner](results/webots_security.json) checks denial paths, owner-only receipts, collection matching, revocation, lockdown, restart and redaction. The [original classification benchmark](results/webots_classification.json) uses fixed test codes and separate sequences.
- The [restart experiment](results/webots_alert_recovery.json) drops an acknowledgment and restarts both controllers. [Process interruption tests](results/alert_receiver.json) exit inside a SQLite insert or after commit before acknowledgment. Both paths retain one row for the original event after retry.
- [Evaluation records](results/REPORT.md) link the independent runs and seven CSV exports. The [manifest](results/evaluation_manifest.json) binds the evaluated source and configuration to the JSON reports.

The views can agree on an incorrect state when both miss an object. A disagreement cannot tell which device failed. A frozen joint already at the commanded position can also escape detection. Hardware calibration, resistance to forced entry, human safety, power interruption, authenticated networking and phone notifications require separate evaluation.
