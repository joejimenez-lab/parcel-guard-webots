# Proposal and final acceptance criteria

The [written proposal](docs/proposal/Package%20Delivery%20Security%20Box%20-%20Written%20Proposal.pdf) defines the classroom simulator targets. [Software requirements](docs/SOFTWARE_REQUIREMENTS.md) lists the behavioral requirements. The [evaluation summary](results/REPORT.md) reports results and denominators.

## Original numerical benchmark

This suite retains fixed fixture credentials for comparison with earlier runs. The interactive box uses owner-issued codes.

| Requirement | Target | Measured result |
|---|---|---|
| R1. Detect occupancy | At least 48 of 50 balanced trials | [50 correct, 25 empty and 25 occupied](results/parcel_trials.csv) |
| R2. Classify events | 15 trials per class, macro F1 at least 0.90 | [60 trials, macro F1 1.00](results/webots_classification.json) |
| R3. Limit false alarms | At most two in 45 non-tamper cases | [Zero in 45](results/classification_trials.csv) |
| R4. Open and close safely | At least 99 complete cycles | [100 of 100](results/motor_cycles.csv) |
| R5. Queue alerts | At least 29 of 30 within one simulated second | [30 of 30 in the same sampled step](results/latency_trials.csv) |
| R6. Recover offline alerts | Ten outages with ten events each | [100 of 100 expected events recovered](results/outage_trials.csv) |
| R7. Reject unauthorized access | No unauthorized unlocks | [Zero in 30 attempts across five categories](results/access_trials.csv) |
| R8–9. Handle blocked bolts and repeated failures | Measured recovery and 60-second cooldown | [Both bolt directions and cooldown passed](results/webots_benchmark.json) |
| R10. Provide local interaction | Sensor readout, controls and event log | [Robot Window checks](results/dashboard_validation.json) |
| R11. Reproduce the results | Separate development and final scenarios, fixed parameters and exported evidence | [Seeds](config/evaluation.json) and [evaluated hashes](results/evaluation_manifest.json) |
| R12. Submit the work | Paper, class presentation and demonstration | [Handoff](SUBMISSION.md) |
| R13–14. Confirm delivery after locking and handle reset safely | Obstructed delivery and reset while open | [Webots edge cases](results/webots_edge_cases.json) and [logic checks](results/robustness.json) |

## Final additions

| Question | Verification |
|---|---|
| Can one box serve repeated deliveries without reset? | [Managed run](results/webots_managed.json) with 45 issued codes, 15 owner recoveries and 60 correct classifications in one session |
| Can a bad request reopen the box? | [34 security policy tests](results/security_layers.json) and [35 assertions in 11 Webots groups](results/webots_security.json) cover expiry, revocation, missing or mismatched roles, lockdown and restart |
| What happens during faults? | [31 recovery tests](results/progress2_regressions.json) and [eight Webots scenario groups](results/webots_progress2.json) cover state recovery, stopped actuators and invalid feedback |
| Do both parcel views work at the edges? | [50 placements](results/webots_sensor_trials.json) include boundary cases. The 25 overhead rays and five horizontal rays each classified 50 of 50 correctly. |
| Can plausible frozen readings hide a parcel? | [Frozen overhead fixture](results/webots_progress2.json) shows the side beams detect occupancy while the overhead distances stay unchanged. The box cancels access, closes, locks, denies entry and records no false delivery. |
| Can the owner verify a delivery and collection? | [Owner receipt checks](results/webots_security.json) verify two distinct deliveries, one correctly matched collection, acknowledgment state, refusal after sign-out and preserved records after restart. |
| What if the reply is lost and both controllers restart? | [One receipt for the retried ID, one sender acknowledgment and zero pending events](results/webots_alert_recovery.json) |
| What if writing the receipt fails? | [Seven receiver checks](results/alert_receiver.json) include exits before and after commit, a blocked commit and an ID conflict |

## Course deliverables

The [final paper](output/final/Parcel%20Guard%20-%20Final%20Report.pdf) includes the team and contents, motivation, related work, data flow, algorithms, evaluation, conclusions and references. The [design](DESIGN.md) explains feedback, motor sequencing, command boundaries and receipt identity. The [user guide](docs/USER_GUIDE.md) covers installation, normal use and fault recovery. The [presentation guide](docs/FINAL_PRESENTATION_GUIDE.md) follows all 22 slides, including the two decision diagrams, a hardware overview and a one-minute Webots demo.

## Interpretation

A parcel placement becomes a confirmed delivery after the views agree, the door closes and the bolt locks. The saved owner receipt records that time. A separate receiver acknowledgment confirms that the simulated endpoint stored the event. A single incident can generate multiple events, each with its own identity.

The project models a single parcel in Webots. The two arrays can miss the same object. A discrepancy signals uncertainty without identifying the faulty device. Physical power failure, forced-entry resistance, hardware calibration and network authentication still require separate testing.
