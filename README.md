# Parcel Guard

Parcel Guard checks for a package from above and from the side. It confirms a delivery only when the two views agree, the door closes and the bolt locks. If a sensor gets stuck, the owner can see which readings disagree.

**CS 5650, Fall 2026** · California State University, Los Angeles

Joshua Guico, Joe Jimenez and Brandon Lopez

[Download the complete project](https://github.com/joejimenez-lab/parcel-guard-webots/raw/refs/heads/main/output/Parcel%20Guard%20-%20Final%20Project.zip) · [Final paper](output/final/Parcel%20Guard%20-%20Final%20Report.pdf) · [PowerPoint](output/final/Parcel%20Guard%20-%20Final%20Presentation.pptx) · [Slide PDF](output/final/Parcel%20Guard%20-%20Final%20Presentation.pdf) · [60-second video](https://github.com/joejimenez-lab/parcel-guard-webots/raw/refs/heads/main/output/final/Parcel%20Guard%20-%20Webots%20Demo.mp4) · [Evaluation](results/REPORT.md)

## Watch the demo

[![Parcel Guard, a secure delivery box in Webots](docs/assets/recovery-preview.jpg)](https://github.com/joejimenez-lab/parcel-guard-webots/raw/refs/heads/main/output/final/Parcel%20Guard%20-%20Webots%20Demo.mp4)

The one-minute demo follows a delivery from code entry to the moment the bolt locks. At 31 seconds the overhead grid freezes. The side beams still detect the parcel, so the box blocks the receipt. At 36 seconds the demo shows how the accelerometer and status light respond to a hard hit. Follow alert #3 through a lost reply and two restarts.

The [presentation guide](docs/FINAL_PRESENTATION_GUIDE.md#video-on-slide-21) explains the recordings and animations. An [18-second clip](output/final/Parcel%20Guard%20-%20Tamper%20Alert%20Recovery.mp4) covers the alert alone.

## Try it without Webots

[Download the interactive demo](https://github.com/joejimenez-lab/parcel-guard-webots/raw/refs/heads/main/output/final/Parcel%20Guard%20-%20Interactive%20Demo.html) and open the HTML file in a browser. This offline replay uses seven recorded Webots states. Switch between **Overhead** and **Side beams**, step through **Frozen grid**, or save either sample receipt. The live controller runs in Webots.

![The box with nine overhead detections and three blocked side beams](docs/assets/final-sensors.png)

## What changed since Progress Report 2

**A second view of the parcel.** Five new horizontal beams sit 8 cm above the floor. In the [frozen-grid demonstration](results/webots_progress2.json), all 25 overhead readings stayed at their empty values. Three side beams detected the parcel. The box cancelled access and locked without confirming a delivery. After the grid recovered, the unverified placement triggered owner review.

**A live sensor view.** The cutaway follows the same measurements as the controller. Teal lines show the overhead grid. Gold lines show the five side beams. The console also shows the hinge angle, bolt travel and recent acceleration.

**A receipt the owner can keep.** The signed-in owner can save a printable record of parcel detection, measured locking, collection and notification status. In [delivery 24](results/webots_security.json), the parcel arrived at 11.040 seconds. The bolt engaged at 12.704 seconds. The 1.664-second gap explains why detection alone cannot confirm delivery.

![The updated console after an impact. The door and bolt are secure, but access still requires owner review.](docs/assets/final-lockdown.png)

## Try a delivery

1. Open [delivery_box.wbt](worlds/delivery_box.wbt) in **Webots R2025a** with Python 3.10 or later. Select real-time speed and open the Parcel Guard Robot Window. Wait for a closed door, locked bolt and empty box.
2. Sign in under **Owner console** with the classroom password `owner-5650`. Choose **Courier delivery** and **Create one-use code**. Copy the eight digits, including any leading zeros.
3. In **Request access**, choose the same purpose and enter the code. Select **Unlock**. With the door open, use **Test controls** to **Place parcel**.
4. Watch the status change when the sensors detect the parcel. Choose **Close and secure**. The delivery event appears after the bolt reaches the locked position. Under **Delivery receipts**, select **Save receipt**.
5. Issue a fresh **Owner collection** code, unlock with that purpose, remove the parcel and close the door. A new courier can now deliver without a reset.

For an incident, let the door settle for a second, then use **Impact**. All issued codes are revoked. Sign in again, resolve any faults and choose **Clear lockdown** once the door and bolt are secure. Issue a new code to continue.

The interactive world uses a local checkpoint and SQLite receipts in `.runtime/`. Keep these private. A new world epoch revokes old credentials. A damaged checkpoint disables access. See the [user guide](docs/USER_GUIDE.md) for recovery and troubleshooting.

## Results and limits

| Test setup | Result | Evidence |
|---|---|---|
| Owner-issued codes, no reset | 15/15 deliveries, 15/15 collections, 15/15 routine handling cases, 15/15 tamper cases | [Webots scenarios](results/webots_managed.json) |
| Owner authentication and permissions | 34 policy tests and 11 simulator groups passed | [Policy](results/security_layers.json) and [Webots](results/webots_security.json) |
| Receiver and sender restart after a lost reply | One duplicate packet, one stored tamper record, one acknowledgment, zero pending | [Retry trace](results/webots_alert_recovery.json) |
| Receipt interruptions | Seven receiver tests passed, including both sides of the commit | [Receiver](results/alert_receiver.json) |
| Robot Window | 69 interface checks passed | [Dashboard](results/dashboard_validation.json) |
| Original benchmark with fixed test codes | 50/50 occupancy decisions, 100/100 actuator cycles, 100/100 offline alerts recovered, 0 unauthorized unlocks in 30 attempts | [Acceptance results](results/REPORT.md) |

The receiver deduplicates by **session and event ID**. A single forced opening can generate separate impact and door-opening events. Both deserve a record. Repeated packets for either event share its original record.

All 33 sensors are simulated. The two distance arrays could still agree incorrectly if both miss a small parcel. The local receiver represents a notification record. These results cover one parcel, scripted scenes and intact storage. They do not establish physical lock strength, recovery from hardware power loss, detection of every stuck sensor or delivery to an external phone.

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
| [Robot Window](plugins/robot_windows/lockbox_window/lockbox_window.html) | Owner console, code entry, sensor readings and test controls |
| [Design](DESIGN.md) and [requirements](REQUIREMENTS.md) | Architecture, sensor thresholds and acceptance criteria |

Use [the final handoff](SUBMISSION.md) for packaging and the [class guide](docs/FINAL_PRESENTATION_GUIDE.md) for the walkthrough. The current files are in `output/final/`. The [November progress report](https://github.com/joejimenez-lab/parcel-guard-webots/releases/tag/v2.6.0) and [October demonstrations](https://github.com/joejimenez-lab/parcel-guard-webots/releases/tag/v2.4.0) are historical.
