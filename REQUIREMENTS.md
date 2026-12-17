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
| R10. Provide local interaction | Sensor readout, controls and event log | [48 dashboard checks](results/dashboard_validation.json) |
| R11. Reproduce the results | Separate development and final scenarios, fixed parameters and exported evidence | [Seeds](config/evaluation.json) and [evaluated hashes](results/evaluation_manifest.json) |
| R12. Submit the work | Paper, class presentation and demonstration | [Handoff](SUBMISSION.md) |
| R13–14. Confirm delivery after locking and handle reset safely | Obstructed delivery and reset while open | [Webots edge cases](results/webots_edge_cases.json) and [logic checks](results/robustness.json) |

## Final additions

| Question | Verification |
|---|---|
| Can one box serve repeated deliveries without reset? | [Managed run](results/webots_managed.json) with 45 issued codes, 15 owner recoveries and 60 correct classifications in one session |
| Can a bad request reopen the box? | [31 security policy checks](results/security_layers.json) and [ten Webots groups](results/webots_security.json) cover expiry, revocation, missing or mismatched roles, lockdown and restart |
| What happens during faults? | [26 controller tests](results/progress2_regressions.json) and [seven scenario groups](results/webots_progress2.json) cover state recovery, stopped actuators and invalid feedback |
| What if the reply is lost and both controllers restart? | [One receipt for the retried ID, one sender acknowledgment and zero pending events](results/webots_alert_recovery.json) |
| What if writing the receipt fails? | [Seven receiver checks](results/alert_receiver.json) include exits before and after commit, a blocked commit and an ID conflict |

## Course deliverables

The [final paper](output/final/Parcel%20Guard%20-%20Final%20Report.pdf) includes the team and contents, motivation, related work, data flow, algorithms, evaluation, conclusions and references. The [design](DESIGN.md) explains feedback, motor sequencing, command boundaries and receipt identity. The [user guide](docs/USER_GUIDE.md) covers installation, normal use and fault recovery. The [presentation guide](docs/FINAL_PRESENTATION_GUIDE.md) follows the 21 slides, including the two decision diagrams, a captioned clip and audience questions.

The project models a single parcel in Webots. Physical power failure, forced-entry resistance, network authentication and reliably identifying plausible frozen readings still require separate testing.
