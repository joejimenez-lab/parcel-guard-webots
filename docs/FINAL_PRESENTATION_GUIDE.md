# Parcel Guard presentation guide

Use the final 21-slide PowerPoint in `output/final/`. The paper and slides use the same two experiments. The original benchmark uses fixed test PINs. The newer continuous run uses owner-issued codes throughout.

## Before class

Open the PowerPoint in slideshow mode. On slide 20, play the 18-second clip. If the viewer leaves a still image, open `Parcel Guard - Tamper Alert Recovery.mp4` in the same folder. The PDF is a static backup. The demo clip shows the earlier console design. Slides 6 and 9 show the revised controls.

## Talk track

| Slides | Main point |
|---|---|
| 1–3 | “If the parcel is inside but the door is still open, would you call that delivered?” Wait for an answer. Explain that delivery requires the parcel, a closed door and a locked bolt. |
| 4–5 | The first version used fixed PINs. The owner can now issue and revoke codes between deliveries. The final evaluation ran 60 scenarios in one session, including recovery from 15 lockdowns. |
| 6–8 | Show how the owner selects a purpose and lifetime. Follow the photos through placement. A fresh collection code authorizes removal. The box can take another delivery without a reset. |
| 9–10 | Point to the closed door and locked bolt during lockdown. Sign-in is still required. Then explain what happens if the receiver saves a tamper alert but its acknowledgment never reaches the box. |
| 11 | The 25 distance sensors detect occupancy. Two position sensors confirm the door and bolt. The accelerometer senses impact. Only the separate test fixture knows the parcel coordinates. |
| 12–13 | Contrast the two test setups. The managed run used 45 codes in 45 authorized cases. The other 15 cases tested tampering. The fixed-code benchmark separately measured occupancy, cycling and denied entry. |
| 14 | “We stopped the process before the database committed the alert, and again just after it committed. The first retry had to create the record. The second only needed an acknowledgment.” |
| 15–19 | Joe covers limits, next steps, team roles and the two flowcharts. The script below follows the slide order. |
| 20 | Play the clip. Follow event 3 from the impact through the dropped reply and both restarts. The retry leaves one record and nothing waiting in the queue. |
| 21 | Invite questions. Ask what evidence the class would want before using a physical box. |

## Joe's section

### 15. Remaining risks

“We’ve shown that the software can recover after a crash. What we still need to check is what happens if the device loses power while it’s writing. There’s also a sensor problem that’s easy to miss. If a distance sensor freezes on a value that looks normal, the controller might believe it. And since we’re working in Webots, we still trust the computer sending the commands. We’d have to authenticate those commands and test the actual lock, enclosure and door before using the box outside.”

### 16. Next steps

“So our first hardware test would be to cut power during a write, bring the box back up and see which records survived. For the frozen sensor issue, we’d compare its readings with a second sensor and count how often the two disagree. We’d also measure a normal delivery and a hard impact so we could set a threshold that tells them apart. For the class demo, we’ll walk through the owner’s side of that process, from issuing a code to recovering the box.”

### 17. Team responsibilities

“This is how we split up the project in our proposal. Joshua took the lead on planning, integration, the presentation and the report. My part was the Webots model, including the enclosure, the sensors and the scenarios we used to test them. Brandon’s focus was the Python controller, the interface and the automated tests. You can see how those pieces fit together in the next two diagrams.”

### 18. Access and delivery

“Starting on the left, the owner creates a one-use code for either delivery or collection. The person at the box enters the code and picks the matching purpose. The box checks the code, its storage and the position of the door and bolt. If a check fails, we follow the red arrow down. Access stays blocked and the box records the reason. If the checks pass, the code is used up and the person has twenty seconds. For a delivery, putting the package inside is only the first step. We follow the bottom row back to the left, and the box confirms delivery once the door closes and the bolt locks.”

### 19. Lockdown and recovery

“Now imagine someone hits the box hard while it’s open. The controller keeps watching the sensors even during approved access. If it detects tampering, we move into the red box here. The current access ends, the owner is signed out and all existing codes are revoked. The owner has to sign back in and resolve any faults. That brings us to the decision at the bottom right. If the owner is signed in and the box is secure, they can clear lockdown and issue fresh codes. Otherwise it stays locked down. Restarting the controller won’t clear the incident or bring back an old code.”

## Live demonstration

1. Use a fresh extracted project in Webots R2025a at real-time speed. Open the Robot Window and wait for a secured, empty box.
2. Enter `owner-5650` and choose **Verify owner**. Select **Courier delivery**, choose **5 minutes**, then **Create one-use code**. Copy the eight digits.
3. Under **Request access**, match the purpose and choose **Unlock**. Wait for the door to open. Select **Test controls**, **Place parcel**, then **Close and secure**. Point out the difference between parcel detection and delivery.
4. Generate an **Owner collection** code and repeat with **Remove parcel**. Close and wait for the bolt to lock.
5. Let the door settle for a second. Select **Disconnect link**, then **Impact**. Observe the queue and lockdown. **Restart controller** restarts the box only. Restore the link, observe the queue drain and point out that lockdown remains.
6. Verify the owner again and clear lockdown once feedback is healthy and the door and bolt are secure. The two-controller test on slide 20 uses an automated runner and isolated storage.

## Questions worth rehearsing

**Why 22 tamper events in 15 scenarios?** Eight impact trials each produced one event. Seven forced openings each produced an impact event and an unauthorized door-opening event. The receiver stores each distinct event once under its session and ID. A repeated packet retains the same ID.

**How strong is 60 out of 60?** It describes four balanced sets of scripted cases in this Webots world. Hardware accuracy and real-world alarm rates still require measurements.

**What does zero queue latency mean?** The controller queued the event during the same simulation step as the sampled threshold crossing. Sensor sampling takes place every 32 milliseconds. Network time and human notification are separate.

**Can the system send a real phone notification?** The demonstration ends at a local SQLite receipt. A mobile delivery service would require its own tests and authentication.
