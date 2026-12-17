# Parcel Guard user guide

## Start the simulator

Use Webots R2025a with Python 3.10 or newer. Open [delivery_box.wbt](../worlds/delivery_box.wbt), select real-time speed, and open the **Robot Window** for Parcel Guard. Let the simulation run until the box has stable readings. A fresh project starts with an empty, secured box.

Choose **Verify owner** after entering the local demo password **owner-5650**. Signing in lets you manage codes and see delivery receipts. Opening the door requires a separate one-use code.

## Reading the box

The PIN pad on the front shows where a courier would enter a code. In Webots, type the eight digits into **Request access** in the Robot Window. One motor slides the bolt back, and another opens the door. When the door closes, a position sensor confirms closure before the bolt moves. A second sensor checks that the bolt has engaged.

The status LED turns green when the box is secure and amber while it is unsecured. A red light takes priority during a fault or lockdown, even if the bolt has locked again. The accelerometer detects hard hits. Check the Robot Window for the reason behind a red light.

## Make a delivery

1. In the owner console, select **Courier delivery**. Choose 1, 5 or 15 simulated minutes. Select **Create one-use code** and copy all eight digits, including any leading zeros.
2. Under **Request access**, choose **Courier delivery**, enter the code and select **Unlock**. The controller consumes the code at approval. The access window lasts up to 20 simulated seconds.
3. Wait for the door to open. Under **Test controls**, select **Place parcel**. The overhead grid and the five horizontal beams should both detect the parcel. The delivery is still pending while the door is open.
4. Choose **Close and secure**. Wait until the door closes and the bolt locks. The controller records a delivery once both views confirm the parcel and the box is secure.
5. For pickup, issue a fresh **Owner collection** code. Select the matching purpose under **Request access** and unlock. After the door opens, select **Remove parcel**, then **Close and secure**. Issue another courier code for the next delivery.

Use **Revoke** on an unused credential to cancel it. An owner session lasts five simulated minutes. Signing in again invalidates the previous session. Five incorrect password attempts pause sign-in for 60 simulated seconds. Code entry has its own 60-second pause after five failed attempts within five simulated minutes.

## Read or print a delivery receipt

While signed in, find **Delivery receipts** below the access controls. Choose a delivery number. The newest delivery appears first. Times are in simulated seconds.

| Field | Meaning |
|---|---|
| Parcel detected | Both sensor views confirmed placement during approved courier access. |
| Box secured | The parcel remained inside when the door closed and the bolt locked. |
| Collection | The time of an authorized pickup, **Awaiting pickup** or **Tracking ended**. |
| Notification | **Receiver confirmed** means the local receiver acknowledged the delivery event. An offline box can show **Awaiting acknowledgment** after a completed delivery. |

Choose **Save receipt** to download an HTML file. Open it offline in a browser and use Print to make a paper copy or save as PDF. The file captures the status at export. Save a new copy after collection or after a delayed acknowledgment arrives.

Tracking ends if a controller restart, tampering, sensor fault or new parcel detection interrupts an open record. Parcel Guard keeps the original delivery and leaves later pickups unassigned to it. The receipt is a local simulation record. No message goes to a phone or delivery service.

## Demonstrate a frozen overhead array

Start with an empty, secured box. This exercise uses real measured distances and deliberately holds the 25 overhead readings constant.

1. Issue and use a courier delivery code. Wait for the door to open.
2. In **Test controls**, choose **Freeze overhead**, then **Place parcel**. In **Inside the box**, compare the unchanged overhead distances with the shorter side readings.
3. The panel briefly checks the two views. Eight consecutive disagreements trigger **Parcel sensors disagree.** Access ends, the door closes and the bolt locks. The panel reports unknown occupancy. No delivery receipt is created.
4. Select **Restore sensor**. After three matching samples, the controller sees the parcel. Because the grant ended before the placement could be confirmed, the controller reports unapproved movement and enters lockdown.
5. Sign in again. Once the readings agree and the door and bolt are secure, choose **Clear lockdown**. Generate a new **Owner collection** code to remove the parcel.

A mismatch means the controller cannot confirm occupancy. The test deliberately freezes the overhead array, but a real disagreement alone would not tell you which sensor failed. An object missed by both views can still escape detection.

## Other test controls

| Control | What to watch |
|---|---|
| **Disconnect link** and **Restore link** | Local sensing and access continue. Pending events drain after the receiver acknowledges them. |
| **Drop 3 ACKs** | The sender retries events. A repeated event identity and matching payload leave the original receiver record intact. |
| **Impact** and **Strong impact** | An unexpected impact can trigger lockdown. A strong impact can also interrupt an approved opening. |
| **Restart controller** | The box reloads its saved events, credential state and lockdown. Owner sessions end. The controller cancels active grants and unconfirmed deliveries. |
| **Invalid sensor** and **Restore sensor** | An impossible distance blocks access. Three stable, valid readings allow recovery. |
| **Block bolt** or **Block door** | Measured motion fails to reach its target. Choose **Release bolt** or **Release door**, then wait for the actual position to recover. |

**Restart controller** restarts the box only. The [two-controller experiment](../results/webots_alert_recovery.json) separately drops an acknowledgment, pauses the link, restarts both controllers and resumes transmission. It ends with one saved tamper record for that event and an empty sender queue.

## Troubleshooting

| Symptom | What to do |
|---|---|
| The box is physically locked but refuses access | Check for a fault or lockdown. Resolve faults, sign in again, then clear lockdown after measured security returns. Issue fresh codes. |
| A code fails | Check purpose, expiry and leading zeros. A successful grant consumes the code even if the door closes early. A courier cannot open an occupied box. |
| The console has paused entry | Let the simulation run. A paused simulation also pauses the cooldown timer. |
| The parcel is visible but a receipt is missing | Check the two parcel views, door and bolt. A fault, tamper event or restart can cancel a pending delivery. Verify owner sign-in before opening the receipt list. |
| Events stay pending | Restore the link. Check the receiver storage warning and local file permissions. Keep the database intact. |
| The saved project starts in lockdown | Recovery preserves incidents. Sign in and clear lockdown after verifying the measured state. Use another extracted project for a clean rehearsal. |

## Local state

The sender saves `.runtime/lockbox-state.json`. The receiver saves `.runtime/alert-receipts.sqlite3`. The sender checkpoint contains a password verifier and the private digest key. Keep both files private. A damaged or unwritable checkpoint blocks access. Preserve it when diagnosing a fault.

The environment variable `PARCEL_GUARD_OWNER_PASSWORD` changes the initial owner password for a fresh project. An existing checkpoint retains its saved verifier. The demonstration supports 128 issued credentials per policy session. Fixed PINs used by the numerical benchmarks cannot open the interactive box. See the [presentation guide](FINAL_PRESENTATION_GUIDE.md) for the class walkthrough.
