"""Produce the offline submission from an explicit list of verified project files."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from check_submission import ROOT, digest, verify

TARGET = ROOT/'output/Parcel Guard - Final Project.zip'
BASE = 'Parcel Guard'
EXTRAS = (
    'README.md', 'SUBMISSION.md', 'DESIGN.md', 'REQUIREMENTS.md', 'THIRD_PARTY_NOTICES.md',
    '.gitignore', '.gitattributes', 'scripts/check_submission.py', 'scripts/package_project.py',
    'scripts/build_final_paper.py', 'scripts/build_walkthrough.py',
    'docs/USER_GUIDE.md', 'docs/FINAL_PRESENTATION_GUIDE.md',
    'docs/SOFTWARE_REQUIREMENTS.md', 'docs/parcel_guard_final.tex',
    'docs/proposal/Package Delivery Security Box - Written Proposal.pdf',
    'docs/assets/final-lockdown.png', 'docs/assets/recovery-preview.jpg',
    'demo-studio/package.json', 'demo-studio/package-lock.json',
    'output/final/SHA256SUMS', 'output/index.html', 'results/evaluation_manifest.json',
    'results/REPORT.md',
)
TRIALS = 'access_trials classification_trials latency_trials managed_trials motor_cycles outage_trials parcel_trials'.split()


def main():
    verify()
    evidence = json.loads((ROOT/'results/evaluation_manifest.json').read_text())
    files = set(EXTRAS) | set(evidence['source_sha256'])
    files.update('results/' + name for name in evidence['reports'])
    files.update('results/' + name + '.csv' for name in TRIALS)
    files.update(line.split('  ', 1)[1] for line in (ROOT/'output/final/SHA256SUMS').read_text().splitlines())
    hashes = {name: digest(ROOT/name) for name in sorted(files)}
    index = (json.dumps({'sha256': hashes}, indent=2) + '\n').encode()
    with tempfile.TemporaryDirectory(dir=TARGET.parent) as work:
        temp = Path(work)
        candidate = temp/TARGET.name
        with ZipFile(candidate, 'w') as bundle:
            for name in [*hashes, 'MANIFEST.json']:
                data = index if name == 'MANIFEST.json' else (ROOT/name).read_bytes()
                info = ZipInfo(f'{BASE}/{name}', (2026, 12, 17, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                bundle.writestr(info, data, compress_type=ZIP_DEFLATED)
        with ZipFile(candidate) as bundle:
            bundle.extractall(temp)
        subprocess.run([sys.executable, 'scripts/check_submission.py'], cwd=temp/BASE, check=True)
        candidate.replace(TARGET)
    TARGET.with_suffix('.zip.sha256').write_text(f'{digest(TARGET)}  {TARGET.name}\n')
    print(f'Checked {len(files)} files and wrote {TARGET}')


if __name__ == '__main__':
    main()
