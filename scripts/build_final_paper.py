"""Build the final paper with pdfLaTeX, IEEEtran and TikZ from docs/."""
import os
from pathlib import Path
import shutil
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs' / 'parcel_guard_final.tex'
BUILD = ROOT / '.build' / 'final-paper'
OUTPUT = ROOT / 'output' / 'final' / 'Parcel Guard - Final Report.pdf'


def main():
    tex = os.environ.get('TEX_BIN') or shutil.which('pdflatex')
    if not tex:
        raise SystemExit('Install pdfLaTeX or set TEX_BIN to its full path.')
    env = os.environ.copy()
    # Prefer packages from this TeX distribution over old copies in the user tree.
    kpse = shutil.which('kpsewhich', path=str(Path(tex).parent)) or shutil.which('kpsewhich')
    if kpse:
        dist = subprocess.check_output([kpse, '-var-value=TEXMFDIST'], text=True).strip()
        if dist:
            env['TEXINPUTS'] = dist + '/tex//' + os.pathsep + env.get('TEXINPUTS', '')
    BUILD.mkdir(exist_ok=True, parents=True)
    for _ in range(3):
        result = subprocess.run([tex, '-halt-on-error', '-interaction=nonstopmode',
                                 '-output-directory', str(BUILD), SOURCE.name],
                                cwd=SOURCE.parent, env=env, text=True, capture_output=True)
        if result.returncode:
            raise SystemExit((result.stdout + result.stderr)[-4000:])
    log = (BUILD / SOURCE.with_suffix('.log').name).read_text(errors='replace')
    failures = ('Overfull ', 'undefined references', 'multiply-defined labels',
                'undefined citations', 'Rerun to get', 'Missing character:')
    issues = [line for line in log.splitlines() if any(key in line for key in failures)]
    if issues:
        raise SystemExit('\n'.join(issues))
    OUTPUT.parent.mkdir(exist_ok=True, parents=True)
    shutil.copyfile(BUILD / SOURCE.with_suffix('.pdf').name, OUTPUT)
    print(OUTPUT)


if __name__ == '__main__':
    main()
