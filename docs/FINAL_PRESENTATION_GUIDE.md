# Parcel Guard presentation guide

Use the final 22-slide PowerPoint in `output/final/`. The paper and slides use the same two experiments. The original benchmark uses fixed test PINs. The newer continuous run uses owner-issued codes throughout.

## Before class

Open the PowerPoint in slideshow mode. Slide 21 contains a 60-second video with music and sound effects. All explanations appear on screen. If the video does not start, click it or open `Parcel Guard - Webots Demo.mp4` in the same folder. The PDF is a static backup. Open the [offline demo](../output/final/Parcel%20Guard%20-%20Interactive%20Demo.html) in a separate browser tab. Use the arrow keys to step through the recorded states. The five side beams are gold and the overhead grid is teal.

## Talk track

| Slides | Main point |
|---|---|
| 1–3 | “If the parcel is inside but the door is still open, would you call that delivered?” Wait for an answer. Explain that delivery requires the parcel, a closed door and a locked bolt. |
| 4–5 | Point out the overhead grid, then the side beams. On slide 5 all 25 overhead readings look empty, but three side beams detect the package. Open **Frozen grid** in the replay to compare the two views. |
| 6–8 | Show how the owner selects a purpose and lifetime. Follow the photos through placement. On the receipt, compare 11.040 seconds with 12.704. That 1.664-second delay is the wait for the lock. A fresh collection code authorizes removal. |
| 9–10 | Point to the closed door and locked bolt during lockdown. Sign-in is still required. Then explain what happens if the receiver saves a tamper alert but its acknowledgment never reaches the box. |
| 11 | The controller reads 33 sensors, runs the motors and saves pending events. Only the separate test fixture knows the actual parcel coordinates. |
| 12–13 | Contrast the two test setups. The managed run used 45 codes in 45 authorized cases. The other 15 cases tested tampering. The fixed-code benchmark separately measured occupancy, cycling and denied entry. |
| 14 | “We stopped the process before the database committed the alert, and again just after it committed. The first retry had to create the record. The second only needed an acknowledgment.” |
| 15–19 | Joe covers limits, next steps, team roles and the two flowcharts. The script below follows the slide order. |
| 20 | Point to the PIN pad, then describe how the motors move the door and bolt. Explain what the sensors measure and how to read the status light. |
| 21 | Let the film play. Watch the side beams when the overhead grid freezes, then follow alert #3 through both restarts. |
| 22 | Invite questions. Ask what evidence the class would want before using a physical box. |

## Sensor explanation for slides 4 and 5

**Slide 4.** “Think of the box as checking three things. Is the package inside? Is the door actually locked? Did someone hit it? The teal dots on top look down at the floor. Here, nine of them see something closer than the floor. The five gold beams check from the side, and three of them see the package too. One position sensor checks the door, another checks the bolt, and the accelerometer feels a hard hit.”

**Slide 5.** “So why do we need two angles? Look at the left side. We froze the overhead readings while the box was empty, then put a package inside. The top still says empty. But on the right, those three gold readings drop to about sixteen centimeters. The box knows something’s wrong. It closes and locks, but it won’t give us a delivery receipt for a transfer it couldn’t verify. Once the readings agree again, the owner can review what happened.”

## Joe's section

### 15. Remaining risks

“We’ve shown that the software can recover after a crash. What we still need to check is what happens if the device loses power while it’s writing. There’s also a sensor problem that’s easy to miss. The side beams catch a stuck overhead grid, but both views could still miss the same small package. And since we’re working in Webots, we still trust the computer sending the commands. We’d have to authenticate those commands and test the actual lock, enclosure and door before using the box outside.”

### 16. Next steps

“So our first hardware test would be to cut power during a write, bring the box back up and see which records survived. Then we’d try different packages on real hardware, freeze one set of readings at a time, and count how often we catch the problem or raise a false alarm. We’d also measure a normal delivery and a hard impact so we could set a threshold that tells them apart. For the class demo, we’ll walk through the owner’s side of that process, from issuing a code to recovering the box.”

### 17. Proposed team roles

“This is how we split up the project in our proposal. Joshua took the lead on planning, integration, the presentation and the report. My part was the Webots model, including the enclosure, the sensors and the scenarios we used to test them. Brandon’s focus was the Python controller, the interface and the automated tests. You can see how those pieces fit together in the next two diagrams.”

### 18. Access and delivery

“Starting on the left, the owner creates a one-use code for either delivery or collection. The person at the box enters the code and picks the matching purpose. The box checks the code, its storage, the parcel readings and the position of the door and bolt. If a check fails, we follow the red arrow down. Access stays blocked and the box records the reason. If the checks pass, the code is used up and the person has twenty seconds. For a delivery, putting the package inside is only the first step. We follow the bottom row back to the left, and the box confirms delivery once the door closes and the bolt locks.”

### 19. Lockdown and recovery

“Now imagine someone hits the box hard while it’s open. The controller keeps watching the sensors even during approved access. If it detects tampering, we move into the red box here. The current access ends, the owner is signed out and all existing codes are revoked. The owner has to sign back in and resolve any faults. That brings us to the decision at the bottom right. If the owner is signed in and the box is secure, they can clear lockdown and issue fresh codes. Otherwise it stays locked down. Restarting the controller won’t clear the incident or bring back an old code.”

## Sensors and controls on slide 20

“You can see the PIN pad on the front. In Webots, we type the code in the Robot Window. One motor pulls back the bolt, then a second motor opens the door. The beams check for the package from above and from the side. Two position sensors tell us if the door closed and the bolt slid back into place. The light turns green when the box is secure and amber when it’s unsecured. If the accelerometer picks up a hard hit, the box goes into lockdown. That’s why the light can stay red even after the door locks.”

## Video on slide 21

**Suggested handoff after slide 20.** “Watch the bolt as the door opens. Then look at the gold beams when the overhead sensors stop responding.”

| Time | What to watch |
|---|---|
| 0–10 s | The owner issues a one-use delivery code. The courier has five minutes to enter it. The eight digits shown are a sample. |
| 10–14 s | The PIN pad marks the access point. In Webots the courier enters the code in the Robot Window. The bolt retracts before the door opens. |
| 14–24 s | An accepted code grants 20 simulated seconds of access. Nine overhead sensors and three side beams detect the parcel. |
| 24–31 s | Separate motors move the door and bolt. The controller checks both positions. Sample receipt 24 shows detection at 11.040 s and locking at 12.704 s in simulation time. |
| 31–36 s | A separate run freezes the overhead readings on “empty.” Three side beams still see the parcel. The box locks and withholds the receipt. |
| 36–41 s | Look for the accelerometer and the status LED. Red warns of a fault or lockdown. |
| 41–53 s | A hard hit triggers lockdown. The local receiver records alert #3, but the reply gets lost. Both controllers restart. The box sends the same event ID again. |
| 53–60 s | The receiver acknowledges the retry, leaving one saved alert and none pending. The owner still has to clear lockdown. |

The film combines Webots recordings from separate runs with the owner interface, a 3D rendering of the simulated box and an animated replay of the alert exchange. The door sequence uses a scripted courier code. The cutaway uses the [recorded parcel readings](../results/webots_security.json) and [frozen grid trial](../results/webots_progress2.json). The [alert trace](../results/webots_alert_recovery.json) records the retry. The film compresses the timing for presentation.

## Live demonstration

1. Use a fresh extracted project in Webots R2025a at real-time speed. Open the Robot Window and wait for a secured, empty box.
2. Enter `owner-5650` and choose **Verify owner**. Select **Courier delivery**, choose **5 minutes**, then **Create one-use code**. Copy the eight digits.
3. Under **Request access** in the Robot Window, match the purpose, enter the eight digits and choose **Unlock**. Wait for the bolt to retract and the door to open. Select **Test controls**, **Place parcel**, then **Close and secure**. Point out the difference between parcel detection and delivery. Choose **Save receipt** and compare the two times.
4. Generate an **Owner collection** code and repeat with **Remove parcel**. Close and wait for the bolt to lock.
5. Let the door settle for a second. Select **Disconnect link**, then **Impact**. Observe the queue and lockdown. **Restart controller** restarts the box only. Restore the link, observe the queue drain and point out that lockdown remains.
6. Verify the owner again and clear lockdown once feedback is healthy and the door and bolt are secure. The two-controller test on slide 21 uses an automated runner and isolated storage.

## Questions worth rehearsing

**Why 22 tamper events in 15 scenarios?** Eight impact trials each produced one event. Seven forced openings each produced an impact event and an unauthorized door-opening event. The receiver stores each distinct event once under its session and ID. A repeated packet retains the same ID.

**How strong is 60 out of 60?** It describes four balanced sets of scripted cases in this Webots world. Hardware accuracy and real-world alarm rates still require measurements.

**What does zero queue latency mean?** The controller queued the event during the same simulation step as the sampled threshold crossing. Sensor sampling takes place every 32 milliseconds. Network time and human notification are separate.

**Can the system send a real phone notification?** The demonstration ends at a local SQLite receipt. A mobile delivery service would require its own tests and authentication.
