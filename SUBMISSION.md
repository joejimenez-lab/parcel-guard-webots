# Parcel Guard final handoff

**CS 5650, Fall 2026** · Dr. Jung Soo Lim

Joshua Guico, Joe Jimenez and Brandon Lopez

Open [the project page](output/index.html) offline after extracting the ZIP. Keep the folders together. This is the December final project. The earlier progress reports and fixed-code walkthroughs belong to prior milestones.

## Classroom files

| Purpose | File |
|---|---|
| Explore the sensor cutaway and sample receipts | [Interactive demo](output/final/Parcel%20Guard%20-%20Interactive%20Demo.html) |
| Upload the nine-page paper | [Final report](output/final/Parcel%20Guard%20-%20Final%20Report.pdf) |
| Present the 22 slides | [PowerPoint with video on slide 21](output/final/Parcel%20Guard%20-%20Final%20Presentation.pptx) |
| Use a static backup | [Slide PDF with video still](output/final/Parcel%20Guard%20-%20Final%20Presentation.pdf) |
| Play the slide 21 video separately | [60-second Webots demo](output/final/Parcel%20Guard%20-%20Webots%20Demo.mp4) |
| Show only the alert retry | [Tamper alert recovery](output/final/Parcel%20Guard%20-%20Tamper%20Alert%20Recovery.mp4) |
| Rehearse and answer questions | [Presentation guide](docs/FINAL_PRESENTATION_GUIDE.md) |
| Edit the paper | [LaTeX source](docs/parcel_guard_final.tex) and [figures](docs/assets/) |
| Review tests | [Results](results/REPORT.md) and [coverage](REQUIREMENTS.md) |

The interactive demo works offline in a browser. Choose **Frozen grid** to see five side beams check the overhead readings. It replays recorded Webots states. Run the interactive world in Webots for live control.

The PowerPoint has no speaker notes or voice recordings. Slides 15–19 cover risks, next steps, team roles, delivery and recovery. Slide 20 explains the PIN pad, door and bolt motors, position sensors, accelerometer and status LED. Slide 21 plays the one-minute film full screen. On-screen text explains the action, so you can mute the music and sound effects. Slide 22 opens the discussion. If a viewer blocks embedded video, open the standalone MP4. The PDF shows a still image.

## Verify and package

Run `python3 scripts/check_submission.py` from the extracted project root. It checks source and evidence hashes, outcome counts, the classroom files and the video embedded in slide 21. In a packaged copy it also checks the complete file list against the included manifest.

After a new evaluation, run `python3 scripts/build_walkthrough.py` to update the replay from the two Webots recordings.

Run `python3 scripts/package_project.py` to rebuild the checked ZIP in `output/`. This packages the current simulation, evaluation source, evidence, written proposal, editable paper, final slides, clip and instructions. Personal recordings, credentials, caches, earlier exports, raw video captures and installed dependencies stay out.

## Rebuild the report

Run `python3 scripts/build_final_paper.py` with pdfLaTeX, IEEEtran, TikZ and the other packages listed in the preamble. The script compiles the paper three times to resolve the contents and references. For a LaTeX editor, open `docs/parcel_guard_final.tex` with `assets/final-lockdown.png`, `assets/final-sensors.png` and `assets/parcel-guard-workflow.png` in the adjacent `assets` directory.

A rebuild can change PDF metadata. Keep the released files for comparison and review changed exports before replacing their checksums. Follow [the README](README.md) to repeat the simulator evaluation in a separate working copy.
