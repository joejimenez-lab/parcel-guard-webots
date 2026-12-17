"""Verify the final classroom files and saved evidence with Python alone."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lockbox.provenance import source_hashes

HANDOFF = (
    'output/final/Parcel Guard - Final Report.pdf',
    'output/final/Parcel Guard - Final Presentation.pdf',
    'output/final/Parcel Guard - Final Presentation.pptx',
    'output/final/Parcel Guard - Webots Demo.mp4',
    'output/final/Parcel Guard - Interactive Demo.html',
    'output/final/Parcel Guard - Tamper Alert Recovery.mp4',
)
REPORTS = ('logic_trials robustness progress2_regressions security_layers alert_receiver '
           'webots_smoke dashboard_validation webots_development webots_sensor_trials '
           'webots_classification webots_benchmark webots_edge_cases webots_progress2 '
           'webots_security webots_alert_recovery webots_managed').split()
NS = {'p': 'http://schemas.openxmlformats.org/presentationml/2006/main',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_deck(deck, movie):
    with ZipFile(deck) as z:
        require(z.testzip() is None, 'Damaged PowerPoint archive')
        root = ET.fromstring(z.read('ppt/presentation.xml'))
        ids = root.findall('p:sldIdLst/p:sldId', NS)
        require(len(ids) == 22, 'Expected 22 slides')
        rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        targets = {r.get('Id'): r.get('Target').split('/')[-1] for r in rels}
        names = [targets[e.get('{%s}id' % NS['r'])] for e in ids]
        sensors = ET.fromstring(z.read('ppt/slides/' + names[3]))
        text = ' '.join(sensors.itertext()).lower()
        for phrase in ('33 sensors', '25 overhead', '5 side', '2 position', '1 accelerometer'):
            require(phrase in text, f'Missing sensor group on slide 4: {phrase}')
        titles = ('Remaining risks', 'Next steps', 'Proposed team roles',
                  'Access and delivery', 'Lockdown and recovery', 'Sensors and controls',
                  'DELIVERY AND TAMPER ALERT RECOVERY')
        for index, title in enumerate(titles, 14):
            tree = ET.fromstring(z.read('ppt/slides/' + names[index]))
            require(title in ''.join(tree.itertext()), f'Unexpected slide {index+1} title')
        controls = ET.fromstring(z.read('ppt/slides/' + names[19]))
        text = ' '.join(' '.join(controls.itertext()).lower().split())
        for phrase in ('pin pad', 'robot window', 'motor', 'door', 'bolt', 'position',
                       'overhead', 'side beams', 'accelerometer', 'led'):
            require(phrase in text, f'Missing control or sensor on slide 20: {phrase}')
        movie_slide = ET.fromstring(z.read('ppt/slides/' + names[20]))
        video = movie_slide.find('.//a:videoFile', NS)
        require(video is not None, 'No native video on slide 21')
        rels = ET.fromstring(z.read(f'ppt/slides/_rels/{names[20]}.rels'))
        link = video.get('{%s}link' % NS['r'])
        targets = {r.get('Id'): r.get('Target') for r in rels if r.get('TargetMode') != 'External'}
        require(targets.get(link) == '../media/recovery.mp4', 'Video must be embedded')
        require(z.read('ppt/media/recovery.mp4') == movie.read_bytes(), 'Embedded movie mismatch')
        closing = ET.fromstring(z.read('ppt/slides/' + names[21]))
        require(''.join(closing.itertext()).strip() == 'Questions?',
                'Unexpected closing slide text')
        for name in z.namelist():
            if name.startswith('ppt/notesSlides/notesSlide') and name.endswith('.xml'):
                notes = ET.fromstring(z.read(name))
                require(not any((t.text or '').strip() for t in notes.findall('.//a:t', NS)),
                        f'Speaker text found in {name}')


def verify(root=ROOT):
    root = Path(root).resolve()
    def load(name):
        return json.loads((root/'results'/f'{name}.json').read_text())

    def check_item(name, expected):
        path = (root/name).resolve()
        require(path.is_relative_to(root) and path.is_file(), f'Invalid or missing file {name}')
        require(digest(path) == expected, f'Hash mismatch for {name}')

    evaluation = load('evaluation_manifest')
    require(evaluation['passed'] and evaluation['configuration_unchanged_during_evaluation'],
            'Source changed during testing')
    # Compare against the current tree as well as individually hashed files.
    if root == ROOT:
        require(source_hashes() == evaluation['source_sha256'], 'Source set differs from evaluated files')
    for name, sha in evaluation['source_sha256'].items():
        check_item(name, sha)
    required = {f'{name}.json' for name in REPORTS}
    require(set(evaluation['reports']) == set(evaluation['report_sha256']) == required,
            'Missing or unexpected report in the evaluation manifest')
    for name in REPORTS:
        check_item(f'results/{name}.json', evaluation['report_sha256'][f'{name}.json'])
        require(load(name)['passed'] is True, f'{name} failed')
    print(f"PASS  {len(evaluation['source_sha256'])} source files and {len(REPORTS)} evidence reports")

    readings = load('webots_sensor_trials')
    require(readings['agreed'] == readings['overhead_correct'] == readings['side_correct'] == 50,
            'The two views no longer match the reported 50 placements')
    fault = load('webots_progress2')
    hidden = fault['parcel_evidence']['hidden_parcel']
    require(all(fault['checks']['frozen_overhead'].values()) and hidden['parcel'] == 'unknown'
            and hidden['latch'] == 'locked' and hidden['last_access_result'] is False
            and not hidden['overhead_present'] and hidden['side_present']
            and hidden['parcel_check'] == 'disagree', 'Frozen overhead grid check failed')
    security = load('webots_security')
    require(all(security['checks']['owner_receipts'].values())
            and len(security['owner_receipts']) == 2, 'Delivery record checks failed')
    from scripts.build_walkthrough import build
    replay = build(root/'results/webots_security.json', root/'results/webots_progress2.json',
                   root/'plugins/robot_windows/lockbox_window')
    require(replay == (root/HANDOFF[4]).read_text(encoding='utf-8'),
            'Offline replay differs from evaluated states. Run scripts/build_walkthrough.py.')
    print('PASS  Parcel views, hidden parcel, owner receipts and offline replay')

    run = load('webots_managed')
    trials = run['trial_details']
    expected = dict(delivery=15, retrieval=15, benign_motion=15, tamper=15)
    require(Counter(t['expected'] for t in trials) == expected and
            all(t['expected'] == t['predicted'] and t['secured'] and not t['pending'] for t in trials)
            and run['correct'] == 60 and run['false_alarms'] == 0 and run['issued_and_consumed'] == 45
            and run['owner_recoveries'] == 15, 'Managed results differ from the final report')
    require(sum(t['event_kinds'].count('tamper') for t in trials) == 22,
            'Recorded tamper event count changed')
    retry = load('webots_alert_recovery')['evidence']['after_retry']
    require(retry['receiver_receipts'] == retry['sender_acknowledgments'] == 1 and
            retry['receiver_duplicate_packets'] == 1 and retry['sender_queue'] == 0, 'Unexpected retry result')
    stops = load('alert_receiver')['process_interruptions']
    for stage, before in [('before_commit', 0), ('after_commit_before_ack', 1)]:
        result = stops[stage]
        require(result['receipts_before_retry'] == before and
                result['receipts_after_retry'] == result['tamper_acknowledgments'] == 1 and
                result['sender_queue'] == 0 and result['lockdown_restored'], f'Failed {stage}')
    print('PASS  Managed run, lost acknowledgment and both interrupted writes')

    sums = (root/'output/final/SHA256SUMS').read_text().splitlines()
    hashes = {line.split('  ', 1)[1]: line.split('  ', 1)[0] for line in sums}
    require(set(HANDOFF).issubset(hashes), 'Classroom file checksums are missing')
    for name, sha in hashes.items():
        check_item(name, sha)
    verify_deck(root/HANDOFF[2], root/HANDOFF[3])
    print('PASS  22 slides, no speaker text, slide 20 controls and matching slide 21 video')

    archive = root/'MANIFEST.json'
    if archive.exists():
        files = json.loads(archive.read_text())['sha256']
        require(set(hashes).issubset(files), 'Incomplete delivery manifest')
        for name, sha in files.items():
            check_item(name, sha)
        print(f'PASS  All {len(files)} packaged files')
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    try:
        verify(parser.parse_args().root)
    except (OSError, BadZipFile, ET.ParseError, IndexError, TypeError, KeyError, ValueError) as exc:
        sys.exit(f'Submission check failed: {exc}')
