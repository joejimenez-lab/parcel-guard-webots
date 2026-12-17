# Parcel Guard

A delivery box in Webots that confirms a delivery only when it detects the parcel, measures a closed door and verifies that the bolt has locked. The owner can issue a separate one-use code for collection. The box keeps working when the simulated message link drops.

**CS 5650, Fall 2026** · California State University, Los Angeles

Joshua Guico, Joe Jimenez and Brandon Lopez

[Download the complete project](https://github.com/joejimenez-lab/parcel-guard-webots/raw/refs/heads/main/output/Parcel%20Guard%20-%20Final%20Project.zip) · [Final paper](output/final/Parcel%20Guard%20-%20Final%20Report.pdf) · [PowerPoint](output/final/Parcel%20Guard%20-%20Final%20Presentation.pptx) · [Slide PDF](output/final/Parcel%20Guard%20-%20Final%20Presentation.pdf) · [18-second demo](output/final/Parcel%20Guard%20-%20Tamper%20Alert%20Recovery.mp4) · [Evaluation](results/REPORT.md)

## What changed in the final version

The interactive controller now has its own continuous evaluation. In a single session the box accepted **45 owner-issued codes** and recovered from **15 lockdowns**. It classified all 60 scenarios correctly, including 15 light bumps during authorized handling. The [trial log](results/managed_trials.csv) shows each action, event ID and result.

A second experiment interrupted the alert receiver either just before it committed a record or just after it committed but before it could reply. In both cases retrying the same alert left **one saved receipt and an empty sender queue**. An unrelated payload with the same ID gets no acknowledgment. [Crash tests](results/alert_receiver.json) · [Webots restart test](results/webots_alert_recovery.json)

![Robot Window after an impact. The door is physically secured and access remains blocked until the owner reviews the incident.](docs/assets/final-lockdown.png)

The new Robot Window separates the measured lock position from permission to open the box. It shows the recovery action during lockdown, explains why a request failed and hides expired owner controls.

## Try a delivery

1. Open [delivery_box.wbt](worlds/delivery_box.wbt) in **Webots R2025a** with Python 3.10 or later. Select real-time speed and open the Parcel Guard Robot Window. Wait for a closed door, locked bolt and empty box.
2. Sign in under **Owner console** with the classroom password `owner-5650`. Choose **Courier delivery** and **Create one-use code**. Copy the eight digits, including any leading zeros.
3. In **Request access**, choose the same purpose and enter the code. Select **Unlock**. With the door open, use **Test controls** to **Place parcel**.
4. Watch the status change when the sensors detect the parcel. Choose **Close and secure**. The delivery event appears after the bolt reaches the locked position.
5. Issue a fresh **Owner collection** code, unlock with that purpose, remove the parcel and close the door. A new courier can now deliver without a reset.

For an incident, let the door settle for a second, then use **Impact**. All issued codes are revoked. Sign in again, resolve any faults and choose **Clear lockdown** once the door and bolt are secure. Issue a new code to continue.

The interactive world uses a local checkpoint and SQLite receipts in `.runtime/`. Keep these private. A new world epoch revokes old credentials. A damaged checkpoint disables access. See the [user guide](docs/USER_GUIDE.md) for recovery and troubleshooting.

## Results and limits

| Test setup | Result | Evidence |
|---|---|---|
| Owner-issued codes, no reset | 15/15 deliveries, 15/15 collections, 15/15 routine handling cases, 15/15 tamper cases | [Webots scenarios](results/webots_managed.json) |
| Owner authentication and permissions | 31 policy tests and 10 simulator groups passed | [Policy](results/security_layers.json) and [Webots](results/webots_security.json) |
| Receiver and sender restart after a lost reply | One duplicate packet, one stored tamper record, one acknowledgment, zero pending | [Retry trace](results/webots_alert_recovery.json) |
| Receipt interruptions | Seven receiver tests passed, including both sides of the commit | [Receiver](results/alert_receiver.json) |
| Robot Window | 48 interface checks passed | [Dashboard](results/dashboard_validation.json) |
| Original benchmark with fixed test codes | 50/50 occupancy decisions, 100/100 actuator cycles, 100/100 offline alerts recovered, 0 unauthorized unlocks in 30 attempts | [Acceptance results](results/REPORT.md) |

The receiver deduplicates by **session and event ID**. A single forced opening can generate separate impact and door-opening events. Both deserve a record. Repeated packets for either event share its original record.

The 5 × 5 distance array, two joint position sensors and door accelerometer are simulated. The local receiver represents a notification record. These results cover one parcel, scripted scenes and intact storage. They do not establish physical lock strength, recovery from hardware power loss, detection of every stuck sensor or delivery to an external phone.

## Check or reproduce the project

Run the saved-evidence check with Python alone from the project root.

```sh
python3 scripts/check_submission.py
```

To regenerate the evidence, use a working copy. Install Webots R2025a, Python 3.10+, Node.js 22+ and npm. The dashboard tests use jsdom from the locked demo dependencies. The simulation itself only needs Webots and Python.

```sh
npm ci --prefix demo-studio --ignore-scripts
python3 scripts/run_all.py
```

The runner finds Webots on the system path or under `/Applications/Webots.app`. Elsewhere set `WEBOTS_BIN` to its executable. Webots must use a compatible Python interpreter. The runner regenerates the worlds and replaces the evidence. Session identifiers and hashes can change on reruns.

## Project map

| Path | Purpose |
|---|---|
| [Control logic](lockbox/core.py) and [credentials](lockbox/security.py) | One-use permissions, event decisions and lockdown |
| [Sensing](lockbox/sensing.py) and [device adapter](controllers/lockbox_controller/lockbox_controller.py) | Measurements, motor control and panel updates |
| [Checkpoint](lockbox/storage.py) and [receiver](lockbox/alert_receiver.py) | Sender recovery and SQLite receipt handling |
| [Managed runner](controllers/managed_runner/managed_runner.py) | Ground truth and assertions for the continuous session |
| [Robot Window](plugins/robot_windows/lockbox_window/lockbox_window.html) | Owner console, keypad, sensor readings and test controls |
| [Design](DESIGN.md) and [requirements](REQUIREMENTS.md) | Architecture, sensor thresholds and acceptance criteria |

Use [the final handoff](SUBMISSION.md) for packaging and the [class guide](docs/FINAL_PRESENTATION_GUIDE.md) for the walkthrough. The current files are in `output/final/`. The [November progress report](https://github.com/joejimenez-lab/parcel-guard-webots/releases/tag/v2.6.0) and [October demonstrations](https://github.com/joejimenez-lab/parcel-guard-webots/releases/tag/v2.4.0) are historical. The slide 20 clip shows the recovery experiment with the earlier console design.
